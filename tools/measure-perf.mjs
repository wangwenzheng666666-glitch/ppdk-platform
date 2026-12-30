/**
 * Take enough taps for a meaningful p95, then screenshot the evidence panel.
 *
 *   node tools/measure-perf.mjs
 */
import { writeFileSync } from 'node:fs'

const CDP = process.env.CDP ?? 'http://127.0.0.1:9222'
const APP = process.env.APP ?? 'http://127.0.0.1:5173/'
const SAMPLES = Number(process.env.SAMPLES ?? 25)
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
    width: 1280, height: 900, deviceScaleFactor: 1, mobile: false,
  })
  await send(ws, 'Page.navigate', { url: APP })
  await sleep(1500)
  await evaluate(ws, 'localStorage.clear()')
  await send(ws, 'Page.reload')
  await sleep(2200)

  await clickByText(ws, 'Adi')
  await sleep(1800)
  await clickByText(ws, 'Count and compare')
  await sleep(1600)

  for (let i = 0; i < SAMPLES; i += 1) {
    await evaluate(ws, `document.querySelector('button.choice')?.click()`)
    await sleep(320)
    await evaluate(ws, `document.querySelector('button.choice')?.click()`)
    await sleep(200)
    await clickByText(ws, 'Next')
    await sleep(500)
  }

  // open the panel and read what it says
  const panel = await evaluate(
    ws,
    `(() => {
       const d = document.querySelector('details');
       if (!d) return null;
       d.setAttribute('open', '');
       d.scrollIntoView({ block: 'start' });
       return d.textContent.replace(/\\s+/g, ' ').slice(0, 300);
     })()`,
  )
  console.log('panel:', panel)

  await sleep(600)
  const { data } = await send(ws, 'Page.captureScreenshot', { format: 'png' })
  writeFileSync('evidence/06-evidence-panel.png', Buffer.from(data, 'base64'))
  console.log('saved evidence/06-evidence-panel.png')

  ws.close()
}

main().catch((err) => {
  console.error('failed:', err.message)
  process.exit(1)
})
