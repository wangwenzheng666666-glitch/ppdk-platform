/**
 * A stored token that the server no longer accepts must not leave the app
 * showing a signed-in user. This plants a stale session and checks that the
 * interface returns to the sign-in screen instead of an error panel.
 *
 *   node tools/check-stale-session.mjs
 */

const CDP = process.env.CDP ?? 'http://127.0.0.1:9222'
const APP = process.env.APP ?? 'http://127.0.0.1:5173/'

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
  await send(ws, 'Page.navigate', { url: APP })
  await sleep(1800)

  // a token the server will reject, in the shape the app stores
  await evaluate(
    ws,
    `localStorage.setItem('ppdk.session.v2', JSON.stringify({
       token: 'stale-token-from-a-reset',
       userId: 'child-1',
       name: 'Adi',
       role: 'teacher',
     }))`,
  )
  await send(ws, 'Page.reload')
  await sleep(3200)

  const state = JSON.parse(
    await evaluate(
      ws,
      `JSON.stringify({
         onSignInScreen: document.body.innerText.includes('Who is learning today?'),
         showsDashboardError: document.body.innerText.includes(
           'Only a teacher account can open the dashboard'
         ),
         session: localStorage.getItem('ppdk.session.v2'),
         heading: document.body.innerText.split('\\n').filter(Boolean)[0] ?? '',
       })`,
    ),
  )

  console.log('first line on screen :', state.heading)
  console.log('back at sign-in      :', state.onSignInScreen ? 'YES' : 'NO')
  console.log('old vague error shown:', state.showsDashboardError ? 'YES' : 'NO')
  console.log('stored session       :', state.session === null ? 'cleared' : 'still there')

  const ok = state.onSignInScreen && state.session === null && !state.showsDashboardError
  console.log('')
  console.log(ok ? 'PASS: a rejected token sends the user back to sign in' : 'FAIL')

  ws.close()
  process.exit(ok ? 0 : 1)
}

main().catch((err) => {
  console.error('check failed:', err.message)
  process.exit(1)
})
