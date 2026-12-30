/**
 * Capture the first item of every activity.
 *
 * Used to show that each activity is answerable without reading: the counting
 * task shows the objects, the literacy task shows a picture of the word, and
 * the shapes task draws the shapes on the buttons.
 */

import { writeFileSync, mkdirSync } from 'node:fs'

const CDP = process.env.CDP ?? 'http://127.0.0.1:9222'
const APP = process.env.APP ?? 'http://127.0.0.1:5173/'
const OUT = process.env.OUT ?? 'evidence'
const CHILD = process.env.CHILD ?? 'Adi'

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
  if (res.exceptionDetails) throw new Error(res.exceptionDetails.text ?? 'evaluate failed')
  return res.result?.value
}

async function shot(ws, name) {
  const { data } = await send(ws, 'Page.captureScreenshot', { format: 'png' })
  writeFileSync(`${OUT}/${name}.png`, Buffer.from(data, 'base64'))
  console.log('saved', `${OUT}/${name}.png`)
}

async function clickByText(ws, needle) {
  return evaluate(
    ws,
    `(() => {
       const els = [...document.querySelectorAll('button')];
       const el = els.find(e => e.textContent && e.textContent.includes(${JSON.stringify(needle)}));
       if (!el) return 'not-found';
       el.click();
       return 'clicked';
     })()`,
  )
}

async function goHome(ws) {
  await evaluate(ws, `document.querySelector('button[aria-label="Leave this activity"]')?.click()`)
  await sleep(1200)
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

  const lessons = await evaluate(
    ws,
    `[...document.querySelectorAll('button.lesson-card')].map(b => b.textContent.trim())`,
  )
  console.log('lessons:', lessons)

  const wanted = [
    ['Count and compare', '13-lesson-counting'],
    ['Letters and sounds', '14-lesson-literacy'],
    ['Shapes', '15-lesson-shapes'],
    ['Look and answer', '18-lesson-picture'],
    ['Match and sort shapes', '25-lesson-shape-match'],
    ['Week 1 check', '23-test-item'],
  ]

  for (const [title, name] of wanted) {
    await goHome(ws)
    console.log(`open ${title}:`, await clickByText(ws, title))
    await sleep(2000)
    const info = await evaluate(
      ws,
      `JSON.stringify({
         visual: document.querySelector('.prompt-visual')?.textContent ?? null,
         prompt: document.querySelector('.prompt')?.textContent ?? null,
         glyphs: [...document.querySelectorAll('.choice-glyph')].map(g => g.textContent),
       })`,
    )
    console.log('  ', info)
    await shot(ws, name)
  }

  ws.close()
  console.log('done')
}

main().catch((err) => {
  console.error('capture failed:', err.message)
  process.exit(1)
})
