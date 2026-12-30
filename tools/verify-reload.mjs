/**
 * Verify a session survives a page reload, for a child and for a teacher.
 *
 * A reload has a stored session but a fresh ApiClient. Before the fix, child
 * effects fired the first request without a token, got 401, and the session
 * was cleared — every refresh signed the user out.
 */
const CDP = process.env.CDP ?? 'http://127.0.0.1:9222'
const APP = process.env.APP ?? 'http://127.0.0.1:5173/'
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

let id = 1
const pending = new Map()
const targets = await (await fetch(`${CDP}/json`)).json()
const page = targets.find((t) => t.type === 'page' && t.url.startsWith(APP)) ?? targets.find((t) => t.type === 'page')
const ws = new WebSocket(page.webSocketDebuggerUrl)
await new Promise((r) => ws.addEventListener('open', r, { once: true }))
ws.addEventListener('message', (evt) => {
  const m = JSON.parse(evt.data)
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m.result); pending.delete(m.id) }
})
const send = (method, params = {}) => new Promise((res) => {
  const i = id++
  pending.set(i, res)
  ws.send(JSON.stringify({ id: i, method, params }))
})
const evalJs = async (expression) => {
  const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })
  return r.exceptionDetails ? 'EXC' : r.result.value
}
const bodyText = async () => String(await evalJs('document.body.innerText')).replace(/\n/g, ' / ')
const click = (text) => evalJs(`(() => {
  const el = [...document.querySelectorAll('button')].find(b => b.textContent && b.textContent.includes(${JSON.stringify(text)}));
  if (!el) return 'not-found'; el.click(); return 'clicked';
})()`)
const hasSession = () => evalJs("!!localStorage.getItem('ppdk.session.v2')")

await send('Network.enable'); await send('Page.enable'); await send('Runtime.enable')
await send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 900, deviceScaleFactor: 1, mobile: false })
await send('Network.emulateNetworkConditions', { offline: false, latency: 0, downloadThroughput: -1, uploadThroughput: -1 })
await send('Page.navigate', { url: APP }); await sleep(1500)
await evalJs('localStorage.clear()')
await send('Page.reload'); await sleep(2200)

// ---- child ----
console.log('sign in as Adi:', await click('Adi'))
await sleep(1800)
console.log('child home shows "My progress":', (await bodyText()).includes('My progress'), '| session stored:', await hasSession())

await send('Page.reload'); await sleep(2500)
console.log('after reload — still on child home:', (await bodyText()).includes('My progress'),
  '| session stored:', await hasSession())

await click('Sign out'); await sleep(1200)
console.log('signed out, on login screen:', (await bodyText()).includes('Who is learning today?'))

// ---- teacher ----
console.log('open teacher form:', await click('Teacher'))
await sleep(900)
await evalJs(`(() => {
  const set = (el, v) => {
    const s = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
    s.call(el, v);
    el.dispatchEvent(new Event('input', { bubbles: true }));
  };
  const i = document.querySelectorAll('input');
  set(i[0], 'admin'); set(i[1], 'admin123');
})()`)
await sleep(300)
console.log('teacher sign in:', await click('Sign in'))
await sleep(2600)
console.log('teacher dashboard shown:', (await bodyText()).includes('Teacher dashboard'), '| session stored:', await hasSession())

await send('Page.reload'); await sleep(2800)
console.log('after reload — still on teacher dashboard:', (await bodyText()).includes('Teacher dashboard'),
  '| session stored:', await hasSession())

// leave the browser signed out for whoever uses it next
await evalJs('localStorage.clear()')
await send('Page.reload'); await sleep(1500)
ws.close()
