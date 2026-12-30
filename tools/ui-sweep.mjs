/**
 * Walk every screen and report JavaScript errors or failed requests.
 *
 * A UI bug rarely shows up as a wrong status code; it shows up as an exception
 * in the console or a request the page gave up on. This script drives the app
 * the way a person would and collects both.
 *
 *   node tools/ui-sweep.mjs
 */

const CDP = process.env.CDP ?? 'http://127.0.0.1:9222'
const APP = process.env.APP ?? 'http://127.0.0.1:5173/'

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
let nextId = 1
const pending = new Map()

const jsErrors = []
const failedRequests = []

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
  if (res.exceptionDetails) {
    jsErrors.push(`evaluate: ${res.exceptionDetails.text}`)
    return undefined
  }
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

async function textOf(ws, selector) {
  return evaluate(
    ws,
    `(() => {
       const el = document.querySelector(${JSON.stringify(selector)});
       return el ? el.textContent.trim().slice(0, 60) : null;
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
    if (msg.method === 'Runtime.exceptionThrown') {
      const d = msg.params.exceptionDetails
      jsErrors.push(d.exception?.description?.split('\n')[0] ?? d.text)
    }
    if (msg.method === 'Runtime.consoleAPICalled' && msg.params.type === 'error') {
      const text = msg.params.args.map((a) => a.value ?? a.description ?? '').join(' ')
      if (text) jsErrors.push(`console: ${text.slice(0, 120)}`)
    }
    if (msg.method === 'Network.responseReceived') {
      const { response } = msg.params
      if (response.status >= 400) {
        failedRequests.push(`${response.status} ${response.url.replace(APP, '/')}`)
      }
    }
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

  // ---- child: every chapter, every activity --------------------------
  console.log('sign in:', await clickByText(ws, 'Adi'))
  await sleep(1800)

  const lessons = await evaluate(
    ws,
    `[...document.querySelectorAll('button.lesson-card .name')].map(e => e.textContent)`,
  )
  console.log('activities on the home screen:', lessons)

  for (const title of lessons ?? []) {
    console.log(`  open "${title}":`, await clickByText(ws, title))
    await sleep(1400)
    const prompt = await textOf(ws, '.prompt')
    await evaluate(ws, `document.querySelector('button.choice')?.click()`)
    await sleep(1000)
    const feedback = await textOf(ws, '.feedback')
    await evaluate(ws, `document.querySelector('button.choice')?.click()`)
    await sleep(600)
    const back = await evaluate(
      ws,
      `document.querySelector('button[aria-label="Leave this activity"]')?.click()`,
    )
    await sleep(900)
    console.log(`     prompt=${JSON.stringify(prompt)} feedback=${JSON.stringify(feedback)}`)
  }

  // ---- child: progress screen -----------------------------------------
  console.log('open progress:', await clickByText(ws, 'My progress'))
  await sleep(1500)
  console.log('  title:', await textOf(ws, '.title'))
  console.log('  back:', await clickByText(ws, 'Back'))
  await sleep(1000)

  console.log('sign out:', await clickByText(ws, 'Sign out'))
  await sleep(1500)

  // ---- teacher: every tab ---------------------------------------------
  console.log('teacher entry:', await clickByText(ws, 'Teacher'))
  await sleep(800)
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
       set(i[0], 'admin'); set(i[1], 'admin123');
     })()`,
  )
  await sleep(300)
  console.log('teacher sign in:', await clickByText(ws, 'Sign in'))
  await sleep(2600)

  for (const tab of ['Children', 'Tests', 'Rewards', 'Reports']) {
    console.log(`  tab ${tab}:`, await clickByText(ws, tab))
    await sleep(1200)
  }

  console.log('  back to children:', await clickByText(ws, 'Children'))
  await sleep(900)
  console.log('  open a record:', await clickByText(ws, 'View'))
  await sleep(1600)
  const backLabel = await textOf(ws, '.topbar button')
  console.log('  back button now says:', JSON.stringify(backLabel))
  console.log('  click it:', await clickByText(ws, backLabel ?? 'Back'))
  await sleep(1200)

  // ---- report ---------------------------------------------------------
  console.log('')
  const noise = jsErrors.filter((e) => !e.includes('favicon'))
  if (noise.length) {
    console.log(`JS ERRORS (${noise.length}):`)
    for (const e of noise.slice(0, 10)) console.log('  -', e)
  } else {
    console.log('no JavaScript errors')
  }

  const failures = [...new Set(failedRequests)].filter(
    (r) => !r.includes('favicon') && !r.startsWith('404 /api/lessons/bank'),
  )
  if (failures.length) {
    console.log(`\nFAILED REQUESTS (${failures.length}):`)
    for (const r of failures.slice(0, 10)) console.log('  -', r)
  } else {
    console.log('no failed requests')
  }

  ws.close()
}

main().catch((err) => {
  console.error('sweep failed:', err.message)
  process.exit(1)
})
