/**
 * Proof that the offline path is real.
 *
 * The claim under test: while the network is down, an answer is held on the
 * device and the server never sees it; when the network returns, the same
 * answer reaches the database without anyone pressing anything.
 *
 * This script does not read the app's own state — it asks the *server* what it
 * has, at each step. If the queue were faked, the "before" and "after" rows
 * would be identical.
 *
 *   node tools/prove-offline.mjs
 */

const CDP = process.env.CDP ?? 'http://127.0.0.1:9222'
const APP = process.env.APP ?? 'http://127.0.0.1:5173/'
const API = process.env.API ?? 'http://127.0.0.1:8000'
const CHILD = process.env.CHILD ?? 'Kavitha'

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
       const els = [...document.querySelectorAll('button')];
       const el = els.find(e => e.textContent && e.textContent.includes(${JSON.stringify(needle)}));
       if (!el) return 'not-found';
       el.click();
       return 'clicked';
     })()`,
  )
}

/** Ask the SERVER how many answers this child has recorded. */
async function serverSays(childName) {
  const login = await fetch(`${API}/api/login/teacher`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: 'admin', password: 'admin123' }),
  }).then((r) => r.json())

  const rows = await fetch(`${API}/api/dashboard/children`, {
    headers: { Authorization: `Bearer ${login.token}` },
  }).then((r) => r.json())

  const row = rows.find((r) => r.name === childName)
  return { solved: row?.solved_items ?? 0, points: row?.points ?? 0 }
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
    width: 1280, height: 900, deviceScaleFactor: 1, mobile: false,
  })

  await send(ws, 'Page.navigate', { url: APP })
  await sleep(1500)
  await evaluate(ws, 'localStorage.clear()')
  await send(ws, 'Page.reload')
  await sleep(2200)

  console.log(`sign in as ${CHILD}:`, await clickByText(ws, CHILD))
  await sleep(1800)

  // Open the activity FIRST, while the network is up: the current question must
  // be loaded and the next one prefetched, otherwise there is nothing to answer
  // offline. This ordering is part of the design, not a shortcut.
  console.log('open activity (online):', await clickByText(ws, 'Look and answer'))
  await sleep(2500)
  const loadedOffline = await evaluate(
    ws,
    `document.querySelectorAll('button.choice').length`,
  )
  console.log('choices loaded while online:', loadedOffline)

  const before = await serverSays(CHILD)
  console.log(`server before      : solved=${before.solved} points=${before.points}`)

  // ---- cut the network for real (Chromium fails the requests) ----
  await send(ws, 'Network.emulateNetworkConditions', {
    offline: true, latency: 0, downloadThroughput: 0, uploadThroughput: 0,
  })
  await sleep(1200)
  console.log(
    'browser online flag:',
    await evaluate(ws, 'navigator.onLine'),
  )

  // answer while offline; the answer can only go to the local queue
  const answered = await evaluate(
    ws,
    `(async () => {
       const sleep = (ms) => new Promise(r => setTimeout(r, ms));
       const btn = document.querySelectorAll('button.choice')[0];
       if (!btn) return 'no-choices';
       btn.click();
       await sleep(1800);
       const badge = [...document.querySelectorAll('.badge')]
         .map(b => b.textContent.trim().replace(/\\s+/g, ' '))
         .join(' | ');
       const feedback = document.querySelector('.feedback')?.textContent ?? '';
       return JSON.stringify({ badge, feedback: feedback.replace(/\\s+/g, ' ').trim() });
     })()`,
  )
  console.log('while offline      :', answered)

  const during = await serverSays(CHILD)
  console.log(`server during outage: solved=${during.solved} points=${during.points}`)

  // ---- restore the network ----
  await send(ws, 'Network.emulateNetworkConditions', {
    offline: false, latency: 0, downloadThroughput: -1, uploadThroughput: -1,
  })
  console.log('network restored, waiting for the queue to drain...')
  await sleep(6000)

  const after = await serverSays(CHILD)
  console.log(`server after       : solved=${after.solved} points=${after.points}`)

  console.log('')
  console.log('--- verdict ---')
  const heldLocally = during.solved === before.solved
  const arrivedLater = after.solved > before.solved
  console.log(`answer withheld from the server while offline : ${heldLocally ? 'YES' : 'NO'}`)
  console.log(`same answer arrived after reconnecting         : ${arrivedLater ? 'YES' : 'NO'}`)
  console.log(
    heldLocally && arrivedLater
      ? '=> the offline queue is real, not simulated in the UI'
      : '=> something did not behave as claimed',
  )

  ws.close()
}

main().catch((err) => {
  console.error('prove failed:', err.message)
  process.exit(1)
})
