/**
 * Check the longest prompt does not overflow at a narrower window.
 *
 *   node tools/check-prompt-wrap.mjs
 */
import { writeFileSync, mkdirSync } from 'node:fs'

const CDP = process.env.CDP ?? 'http://127.0.0.1:9222'
const APP = process.env.APP ?? 'http://127.0.0.1:5173/'
const WIDTH = Number(process.env.WIDTH ?? 1024)
const HEIGHT = Number(process.env.HEIGHT ?? 768)

mkdirSync('evidence', { recursive: true })
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
let nextId = 1
const pending = new Map()

function send(ws, method, params = {}) {
  const id = nextId++
  ws.send(JSON.stringify({ id, method, params }))
  return new Promise((resolve, reject) => pending.set(id, { resolve, reject }))
}

async function evaluate(ws, expression) {
  const res = await send(ws, 'Runtime.evaluate', {
    expression, awaitPromise: true, returnByValue: true,
  })
  return res.result?.value
}

async function clickByText(ws, needle) {
  return evaluate(
    ws,
    `(() => {
       const el = [...document.querySelectorAll('button')]
         .find(e => e.textContent && e.textContent.includes(${JSON.stringify(needle)}));
       if (!el) return 'not-found';
       el.click();
       return 'clicked';
     })()`,
  )
}

async function main() {
  const targets = await (await fetch(`${CDP}/json`)).json()
  const page = targets.find((t) => t.type === 'page' && t.url.startsWith(APP)) ?? targets.find((t) => t.type === 'page')
  const ws = new WebSocket(page.webSocketDebuggerUrl)
  await new Promise((r) => ws.addEventListener('open', r, { once: true }))
  ws.addEventListener('message', (evt) => {
    const msg = JSON.parse(evt.data)
    if (msg.id && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id)
      pending.delete(msg.id)
      if (msg.error) reject(new Error(JSON.stringify(msg.error)))
      else resolve(msg.result)
    }
  })

  await send(ws, 'Page.enable')
  await send(ws, 'Runtime.enable')
  await send(ws, 'Emulation.setDeviceMetricsOverride', {
    width: WIDTH, height: HEIGHT, deviceScaleFactor: 1, mobile: false,
  })
  await send(ws, 'Page.navigate', { url: APP })
  await sleep(1500)
  await evaluate(ws, 'localStorage.clear()')
  await send(ws, 'Page.reload')
  await sleep(2200)

  await clickByText(ws, 'Adi')
  await sleep(1800)
  const lesson = process.env.LESSON ?? 'Look and answer'
  await clickByText(ws, lesson)
  await sleep(1600)

  const info = await evaluate(
    ws,
    `(() => {
       const p = document.querySelector('.prompt');
       const r = p.getBoundingClientRect();
       return JSON.stringify({
         text: p.textContent,
         lines: Math.round(r.height / parseFloat(getComputedStyle(p).lineHeight)),
         width: Math.round(r.width),
         viewport: window.innerWidth,
         scrollWidth: document.documentElement.scrollWidth,
         overflow: document.documentElement.scrollWidth > window.innerWidth,
       });
     })()`,
  )
  console.log('at', WIDTH + 'x' + HEIGHT, '->', info)

  const { data } = await send(ws, 'Page.captureScreenshot', { format: 'png' })
  writeFileSync(`evidence/26-narrow-${WIDTH}.png`, Buffer.from(data, 'base64'))
  console.log(`saved evidence/26-narrow-${WIDTH}.png`)

  ws.close()
}

main().catch((err) => {
  console.error('failed:', err.message)
  process.exit(1)
})
