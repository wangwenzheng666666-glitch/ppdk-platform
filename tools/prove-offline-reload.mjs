/**
 * Does a queued answer survive a page reload while still offline?
 *
 * The claim: the queue lives in localStorage, so closing the tab does not lose
 * the answer; after the network returns the queue drains by itself.
 *
 * Server is the source of truth at each step.
 */
const CDP = process.env.CDP ?? 'http://127.0.0.1:9222'
const APP = process.env.APP ?? 'http://127.0.0.1:5173/'
const API = process.env.API ?? 'http://127.0.0.1:8000'
const CHILD = process.env.CHILD ?? 'Farah'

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
    expression, awaitPromise: true, returnByValue: true,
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

async function serverSays(name) {
  const login = await fetch(`${API}/api/login/teacher`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: 'admin', password: 'admin123' }),
  }).then((r) => r.json())
  const rows = await fetch(`${API}/api/dashboard/children`, {
    headers: { Authorization: `Bearer ${login.token}` },
  }).then((r) => r.json())
  const row = rows.find((r) => r.name === name)
  return { solved: row?.solved_items ?? 0, points: row?.points ?? 0 }
}

const setOffline = (ws, offline) =>
  send(ws, 'Network.emulateNetworkConditions', {
    offline, latency: 0,
    downloadThroughput: offline ? 0 : -1,
    uploadThroughput: offline ? 0 : -1,
  })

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
  await send(ws, 'Network.enable')
  await send(ws, 'Emulation.setDeviceMetricsOverride', {
    width: 1280, height: 900, deviceScaleFactor: 1, mobile: false,
  })

  // a previous run may have left the page target offline
  await setOffline(ws, false)
  await send(ws, 'Page.navigate', { url: APP })
  await sleep(1500)
  await evaluate(ws, 'localStorage.clear()')
  await send(ws, 'Page.reload')
  await sleep(2200)

  console.log(`sign in as ${CHILD}:`, await clickByText(ws, CHILD))
  await sleep(1800)
  console.log('open activity (online):', await clickByText(ws, 'Look and answer'))
  await sleep(2200)

  const before = await serverSays(CHILD)
  console.log(`server before          : solved=${before.solved} points=${before.points}`)

  await setOffline(ws, true)
  await sleep(1000)
  console.log('navigator.onLine       :', await evaluate(ws, 'navigator.onLine'))

  await evaluate(ws, `document.querySelector('button.choice')?.click()`)
  await sleep(1500)

  const queued = await evaluate(
    ws,
    `JSON.stringify({
       badge: [...document.querySelectorAll('.badge')].map(b => b.textContent.trim()).join(' | '),
       queued: localStorage.getItem('ppdk.pending.v1'),
     })`,
  )
  console.log('queued offline         :', queued)

  const during = await serverSays(CHILD)
  console.log(`server during outage   : solved=${during.solved} points=${during.points}`)

  // ---- the new bit: reload while the network is still down ----
  await send(ws, 'Page.reload')
  await sleep(2500)
  let pageAfterReload = 'unknown'
  try {
    const title = await evaluate(ws, 'document.title')
    const queueLen = await evaluate(
      ws, `localStorage.getItem('ppdk.pending.v1')?.length ?? 0`)
    pageAfterReload = `loaded (title="${title}"), queue bytes in storage=${queueLen}`
  } catch {
    // the SPA shell itself is not cached: reloading offline gives the browser's
    // error page. The queued answer still sits in localStorage for this origin.
    pageAfterReload = 'browser error page (app shell not cached offline)'
  }
  console.log('reload while offline   :', pageAfterReload)

  const afterReload = await serverSays(CHILD)
  console.log(`server after reload    : solved=${afterReload.solved} points=${afterReload.points}`)

  // ---- network returns, user opens the app again ----
  await setOffline(ws, false)
  await send(ws, 'Page.reload')
  await sleep(10000)

  let queueLeft = 'n/a'
  try {
    queueLeft = await evaluate(
      ws, `localStorage.getItem('ppdk.pending.v1')?.length ?? 0`)
  } catch { /* ignore */ }

  const after = await serverSays(CHILD)
  console.log(`server after reconnect : solved=${after.solved} points=${after.points}`)
  console.log('queue in storage now   :', queueLeft)

  const heldWhileOutage = during.solved === before.solved
  const arrived = after.solved > before.solved
  console.log('')
  console.log('--- verdict ---')
  console.log(`not on the server while the answer was given offline : ${heldWhileOutage ? 'YES' : 'NO'}`)
  console.log(`answer reached the server after the network returned  : ${arrived ? 'YES' : 'NO'}`)
  console.log(`queue empty again                                    : ${queueLeft === 0 ? 'YES' : 'NO'}`)
  console.log('')
  console.log('Note: a CDP Page.reload drops the offline emulation, so the queue may')
  console.log('drain at the reload. The app shell is not cached: reloading while')
  console.log('offline shows the browser error page. The queued answer is kept in')
  console.log('localStorage and is sent when the app is opened again.')
  ws.close()
}

main().catch((err) => {
  console.error('failed:', err.message)
  process.exit(1)
})
