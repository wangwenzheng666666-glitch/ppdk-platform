/**
 * Capture the comparing question inside the numeracy lesson.
 *
 * The lesson no longer asks "how many X?" ten times; four of its items ask the
 * child to compare two groups, which is the point of this screenshot.
 */

import { writeFileSync, mkdirSync } from 'node:fs'

const CDP = process.env.CDP ?? 'http://127.0.0.1:9222'
const APP = process.env.APP ?? 'http://127.0.0.1:5173/'
const OUT = process.env.OUT ?? 'evidence'
const CHILD = process.env.CHILD ?? 'Adi'
const LESSON = process.env.LESSON ?? 'Count and compare'
const SKIP = Number(process.env.SKIP ?? 3)

mkdirSync(OUT, { recursive: true })

let nextId = 1
const pending = new Map()
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

function send(ws, method, params = {}) {
  const id = nextId++
  ws.send(JSON.stringify({ id, method, params }))
  return new Promise((resolve, reject) => pending.set(id, { resolve, reject }))
}

async function evaluate(ws, expression) {
  const res = await send(ws, 'Runtime.evaluate', {
    expression,
    awaitPromise: true,
    returnByValue: true,
  })
  if (res.exceptionDetails) throw new Error(res.exceptionDetails.text ?? 'eval failed')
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
  if (!page) throw new Error('no page target')

  const ws = new WebSocket(page.webSocketDebuggerUrl)
  await new Promise((resolve, reject) => {
    ws.addEventListener('open', resolve, { once: true })
    ws.addEventListener('error', reject, { once: true })
  })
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

  console.log('sign in:', await clickByText(ws, CHILD))
  await sleep(1800)
  console.log('open lesson:', await clickByText(ws, LESSON))
  await sleep(1600)

  for (let step = 0; step < SKIP; step += 1) {
    await evaluate(ws, `document.querySelector('button.choice')?.click()`)
    await sleep(900)
    await clickByText(ws, 'Next')
    await sleep(1200)
  }

  const info = await evaluate(
    ws,
    `JSON.stringify({
       prompt: document.querySelector('.prompt')?.textContent ?? null,
       visual: document.querySelector('.prompt-visual')?.textContent ?? null,
       glyphs: [...document.querySelectorAll('.choice-glyph')].map(g => g.textContent),
     })`,
  )
  console.log('on screen:', info)

  const { data } = await send(ws, 'Page.captureScreenshot', { format: 'png' })
  writeFileSync(`${OUT}/24-count-and-compare.png`, Buffer.from(data, 'base64'))
  console.log(`saved ${OUT}/24-count-and-compare.png`)

  ws.close()
}

main().catch((err) => {
  console.error('capture failed:', err.message)
  process.exit(1)
})
