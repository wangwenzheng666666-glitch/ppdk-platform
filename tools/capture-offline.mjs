/**
 * Capture the offline-resilience evidence.
 *
 * Drives the running app through a real network outage using CDP network
 * emulation, so the screenshots show actual behaviour rather than a mock-up:
 * answers queued while offline, then drained on reconnect, then visible to the
 * teacher.
 */

import { writeFileSync, mkdirSync } from 'node:fs'

const CDP = process.env.CDP ?? 'http://127.0.0.1:9222'
const APP = process.env.APP ?? 'http://127.0.0.1:5173/'
const OUT = process.env.OUT ?? 'evidence'
const CHILD = process.env.CHILD ?? 'Mei Ling'
const LESSON = process.env.LESSON ?? 'Shapes'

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

async function shot(ws, name, beyond = false) {
  const { data } = await send(ws, 'Page.captureScreenshot', {
    format: 'png',
    ...(beyond ? { captureBeyondViewport: true } : {}),
  })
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

const badgeText = (ws) =>
  evaluate(ws, `document.querySelector('.badge')?.textContent ?? ''`)

async function setOffline(ws, offline) {
  await send(ws, 'Network.emulateNetworkConditions', {
    offline,
    latency: 0,
    downloadThroughput: offline ? 0 : -1,
    uploadThroughput: offline ? 0 : -1,
  })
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
  await send(ws, 'Network.enable')
  await send(ws, 'Emulation.setDeviceMetricsOverride', {
    width: 1280,
    height: 900,
    deviceScaleFactor: 1,
    mobile: false,
  })

  // clean slate
  await send(ws, 'Page.navigate', { url: APP })
  await sleep(1500)
  await evaluate(ws, 'localStorage.clear()')
  await send(ws, 'Page.reload')
  await sleep(2200)

  console.log('sign in:', await clickByText(ws, CHILD))
  await sleep(1800)
  console.log('open lesson:', await clickByText(ws, LESSON))
  await sleep(2200) // let the item load and the next one prefetch

  // ---- cut the network ----
  await setOffline(ws, true)
  await sleep(800)
  console.log('online flag after outage:', await evaluate(ws, 'navigator.onLine'))
  await shot(ws, '07-offline-detected')
  console.log('badge:', await badgeText(ws))

  // answer question 1 while offline
  await evaluate(ws, `document.querySelectorAll('button.choice')[0]?.click()`)
  await sleep(1200)
  await shot(ws, '08-offline-answer-saved')
  console.log('badge:', await badgeText(ws))

  // advance to question 2 (served from the prefetched cache)
  console.log('next:', await clickByText(ws, 'Next'))
  await sleep(1200)
  const prompt2 = await evaluate(ws, `document.querySelector('.prompt')?.textContent ?? ''`)
  console.log('question 2 prompt:', prompt2)

  await evaluate(ws, `document.querySelectorAll('button.choice')[1]?.click()`)
  await sleep(1200)
  await shot(ws, '09-offline-two-queued')
  console.log('badge:', await badgeText(ws))

  // ---- restore the network ----
  await setOffline(ws, false)
  await sleep(3500)
  console.log('badge after reconnect:', await badgeText(ws))
  await shot(ws, '10-back-online-synced')

  // ---- prove the answers reached the teacher ----
  console.log('sign out:', await clickByText(ws, 'Sign out'))
  await sleep(1200)
  console.log('teacher:', await clickByText(ws, 'Teacher'))
  await sleep(900)
  await shot(ws, '11-teacher-sign-in')

  // the teacher path needs real credentials: fill the form like a human would
  const filled = await evaluate(
    ws,
    `(() => {
       const setVal = (el, v) => {
         const setter = Object.getOwnPropertyDescriptor(
           window.HTMLInputElement.prototype, 'value').set;
         setter.call(el, v);
         el.dispatchEvent(new Event('input', { bubbles: true }));
       };
       const inputs = document.querySelectorAll('input');
       if (inputs.length < 2) return 'no-form';
       setVal(inputs[0], ${JSON.stringify(process.env.TEACHER ?? 'admin')});
       setVal(inputs[1], ${JSON.stringify(process.env.PASSWORD ?? 'admin123')});
       return 'filled';
     })()`,
  )
  console.log('teacher form:', filled)
  await sleep(500)
  console.log('submit:', await clickByText(ws, 'Sign in'))
  await sleep(2200)
// viewport only: the document embeds this shot, and a full-page capture of the
// taller dashboard pushes the submission past its two-page limit
await shot(ws, '12-teacher-sees-synced-progress')

  ws.close()
  console.log('done')
}

main().catch((err) => {
  console.error('capture failed:', err.message)
  process.exit(1)
})

