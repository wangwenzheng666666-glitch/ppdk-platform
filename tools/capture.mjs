/**
 * Capture demo screenshots by driving the running app over the Chrome
 * DevTools Protocol.  Used to produce the evidence images for Assignment 2.
 *
 * Usage:
 *   1. start the backend   (uvicorn backend.main:app --port 8000)
 *   2. start the frontend  (npm run dev)
 *   3. start Edge headless with --remote-debugging-port=9222
 *   4. node tools/capture.mjs
 */

import { writeFileSync, mkdirSync } from 'node:fs'

const CDP = process.env.CDP ?? 'http://127.0.0.1:9222'
const APP = process.env.APP ?? 'http://127.0.0.1:5173/'
const OUT = process.env.OUT ?? 'evidence'

mkdirSync(OUT, { recursive: true })

let nextId = 1
const pending = new Map()

function send(ws, method, params = {}) {
  const id = nextId++
  ws.send(JSON.stringify({ id, method, params }))
  return new Promise((resolve, reject) => pending.set(id, { resolve, reject }))
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

async function evaluate(ws, expression) {
  const res = await send(ws, 'Runtime.evaluate', {
    expression,
    awaitPromise: true,
    returnByValue: true,
  })
  if (res.exceptionDetails) {
    throw new Error(res.exceptionDetails.text ?? 'evaluate failed')
  }
  return res.result?.value
}

async function shot(ws, name) {
  const { data } = await send(ws, 'Page.captureScreenshot', { format: 'png' })
  const path = `${OUT}/${name}.png`
  writeFileSync(path, Buffer.from(data, 'base64'))
  console.log('saved', path)
}

/** Click the first element whose visible text contains `needle`. */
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

async function main() {
  const targets = await (await fetch(`${CDP}/json`)).json()
  const page = targets.find((t) => t.type === 'page' && t.url.startsWith(APP)) ?? targets.find((t) => t.type === 'page')
  if (!page) throw new Error('no page target; is the browser running with --remote-debugging-port?')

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
    width: 1280,
    height: 900,
    deviceScaleFactor: 1,
    mobile: false,
  })

  // 1. sign-in (clear any session left over from a previous run first)
  await send(ws, 'Page.navigate', { url: APP })
  await sleep(1500)
  await evaluate(ws, 'localStorage.clear()')
  await send(ws, 'Page.reload')
  await sleep(2500)
  await shot(ws, '01-sign-in')

  // 2. child home
  console.log('click child:', await clickByText(ws, 'Adi'))
  await sleep(1800)
  await shot(ws, '02-child-home')

  // 3. activity screen
  console.log('open lesson:', await clickByText(ws, 'Count and compare'))
  await sleep(1800)
  await shot(ws, '03-activity')

  // 4. wrong answer -> hint
  const choices = await evaluate(
    ws,
    `[...document.querySelectorAll('button.choice')].map(b => b.textContent)`,
  )
  console.log('choices:', choices)
  await evaluate(ws, `document.querySelectorAll('button.choice')[1]?.click()`)
  await sleep(1400)
  await shot(ws, '04-feedback-wrong')

  // 5. correct answer on the retry
  await evaluate(ws, `document.querySelectorAll('button.choice')[0]?.click()`)
  await sleep(1600)
  await shot(ws, '05-feedback-correct')

  // 6. evidence panel open (it sits below the fold, so scroll and grow the page)
  await evaluate(
    ws,
    `(() => {
       const d = document.querySelector('details.dev');
       if (d) d.setAttribute('open','');
       window.scrollTo(0, document.body.scrollHeight);
       return d ? 'opened' : 'no-panel';
     })()`,
  )
  await sleep(700)
  {
    const { data } = await send(ws, 'Page.captureScreenshot', {
      format: 'png',
      captureBeyondViewport: true,
    })
    writeFileSync(`${OUT}/06-evidence-panel.png`, Buffer.from(data, 'base64'))
    console.log('saved', `${OUT}/06-evidence-panel.png`)
  }

  ws.close()
  console.log('done')
}

main().catch((err) => {
  console.error('capture failed:', err.message)
  process.exit(1)
})

