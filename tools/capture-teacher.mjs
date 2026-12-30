/**
 * Capture the two screens that carry the Assignment 1 features added later:
 * the child's task list and the teacher's dashboard with assignments, rewards
 * and reports.
 */

import { writeFileSync, mkdirSync } from 'node:fs'

const CDP = process.env.CDP ?? 'http://127.0.0.1:9222'
const APP = process.env.APP ?? 'http://127.0.0.1:5173/'
const OUT = process.env.OUT ?? 'evidence'
const CHILD = process.env.CHILD ?? 'Adi'
const USER = process.env.TEACHER ?? 'admin'
const PASS = process.env.PASSWORD ?? 'admin123'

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

  // ---- child home with assigned tasks ----
  console.log('sign in:', await clickByText(ws, CHILD))
  await sleep(2200)
  // full page: the test a teacher sent sits below the curriculum
  await shot(ws, '16-child-home-tasks', true)

  // ---- teacher dashboard ----
  console.log('sign out:', await clickByText(ws, 'Sign out'))
  await sleep(1200)
  console.log('teacher entry:', await clickByText(ws, 'Teacher'))
  await sleep(900)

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
       setVal(inputs[0], ${JSON.stringify(USER)});
       setVal(inputs[1], ${JSON.stringify(PASS)});
       return 'filled';
     })()`,
  )
  console.log('teacher form:', filled)
  await sleep(400)
  console.log('submit:', await clickByText(ws, 'Sign in'))
  await sleep(2600)
  await shot(ws, '17-teacher-dashboard-full', true)

  // the dashboard is four tabs now
  console.log('tests tab:', await clickByText(ws, 'Tests'))
  await sleep(1400)
  await shot(ws, '21-teacher-tests', true)

  console.log('rewards tab:', await clickByText(ws, 'Rewards'))
  await sleep(1000)
  await shot(ws, '22-teacher-rewards', true)

  console.log('children tab:', await clickByText(ws, 'Children'))
  await sleep(1000)

  // ---- one child's per-question record ----
  console.log('open record:', await clickByText(ws, 'View'))
  await sleep(2200)
  await shot(ws, '19-teacher-record', true)

  ws.close()
  console.log('done')
}

main().catch((err) => {
  console.error('capture failed:', err.message)
  process.exit(1)
})
