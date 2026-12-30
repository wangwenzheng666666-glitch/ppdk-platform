/**
 * Check the dashboard's back button is contextual: from a child's record it
 * returns to the class list, and its label says so.
 *
 *   node tools/check-back-button.mjs
 */

const CDP = process.env.CDP ?? 'http://127.0.0.1:9222'
const APP = process.env.APP ?? 'http://127.0.0.1:5173/'
const USER = process.env.TEACHER ?? 'admin'
const PASS = process.env.PASSWORD ?? 'admin123'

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

const backLabel = (ws) =>
  evaluate(
    ws,
    `(() => {
       const bar = document.querySelector('.topbar');
       const b = bar && bar.querySelector('button');
       return b ? b.textContent.trim() : 'no-button';
     })()`,
  )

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

  await clickByText(ws, 'Teacher')
  await sleep(900)
  await evaluate(
    ws,
    `(() => {
       const set = (el, v) => {
         const s = Object.getOwnPropertyDescriptor(
           window.HTMLInputElement.prototype, 'value').set;
         s.call(el, v);
         el.dispatchEvent(new Event('input', { bubbles: true }));
       };
       const i = document.querySelectorAll('input');
       set(i[0], ${JSON.stringify(USER)});
       set(i[1], ${JSON.stringify(PASS)});
     })()`,
  )
  await sleep(300)
  await clickByText(ws, 'Sign in')
  await sleep(2600)

  console.log('dashboard, nothing open :', await backLabel(ws))

  console.log('open a record           :', await clickByText(ws, 'View'))
  await sleep(2000)
  console.log('record open             :', await backLabel(ws))

  await clickByText(ws, 'Adi')
  await sleep(1200)
  const afterBack = await evaluate(
    ws,
    `(() => {
       const tab = document.querySelector('.tab--active');
       const bar = document.querySelector('.topbar').querySelector('button');
       return JSON.stringify({
         tab: tab ? tab.textContent.trim() : '',
         back: bar.textContent.trim(),
       });
     })()`,
  )
  console.log('after back              :', afterBack)

  ws.close()
}

main().catch((err) => {
  console.error('check failed:', err.message)
  process.exit(1)
})
