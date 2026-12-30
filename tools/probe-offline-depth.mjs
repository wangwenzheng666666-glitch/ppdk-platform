/**
 * How far can a child get with the network down?
 *
 * The design prefetches one question ahead, so the honest answer is a number:
 * cut the connection, then keep pressing "Next" and see which questions still
 * appear. Anything already fetched works; the first one that was never fetched
 * shows the offline notice instead.
 *
 *   node tools/probe-offline-depth.mjs
 */

const CDP = process.env.CDP ?? 'http://127.0.0.1:9222'
const APP = process.env.APP ?? 'http://127.0.0.1:5173/'
const CHILD = process.env.CHILD ?? 'Farah'
const LESSON = process.env.LESSON ?? 'Count the apples'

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

/** What is on screen right now? */
async function whatsOnScreen(ws) {
  return evaluate(
    ws,
    `(() => {
       const prompt = document.querySelector('.prompt')?.textContent ?? '';
       const counter = [...document.querySelectorAll('.muted')]
         .map(e => e.textContent.trim())
         .find(t => /^\\d+ \\/ \\d+$/.test(t)) ?? '';
       const notice = [...document.querySelectorAll('.feedback, p.muted')]
         .map(e => e.textContent.trim())
         .find(t => t.includes('offline') || t.includes('not available')) ?? '';
       const choices = document.querySelectorAll('button.choice').length;
       return JSON.stringify({ prompt, counter, choices, notice });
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
  await send(ws, 'Network.enable')
  await send(ws, 'Emulation.setDeviceMetricsOverride', {
    width: 1280, height: 900, deviceScaleFactor: 1, mobile: false,
  })

  await send(ws, 'Page.navigate', { url: APP })
  await sleep(1500)
  await evaluate(ws, 'localStorage.clear()')
  await send(ws, 'Page.reload')
  await sleep(2200)

  await clickByText(ws, CHILD)
  await sleep(1800)
  await clickByText(ws, LESSON)
  await sleep(2500)

  console.log('online, question on screen:')
  console.log('  ', await whatsOnScreen(ws))

  // give the prefetch of question 2 time to land (0 = simulate a fast tapper)
  await sleep(Number(process.env.PREFETCH_WAIT ?? 1500))

  await send(ws, 'Network.emulateNetworkConditions', {
    offline: true, latency: 0, downloadThroughput: 0, uploadThroughput: 0,
  })
  await sleep(1200)
  console.log('\nnetwork cut. navigator.onLine =', await evaluate(ws, 'navigator.onLine'))

  for (let step = 1; step <= 4; step += 1) {
    // answer whatever is on screen, then try to move on
    const answered = await evaluate(
      ws,
      `(() => {
         const b = document.querySelector('button.choice');
         if (!b) return 'no-choices';
         b.click();
         return 'answered';
       })()`,
    )
    await sleep(1600)
    const nextButton = await clickByText(ws, 'Next')
    await sleep(1800)
    console.log(`\nafter answering + Next (round ${step}): answered=${answered} next=${nextButton}`)
    console.log('  ', await whatsOnScreen(ws))
  }

  await send(ws, 'Network.emulateNetworkConditions', {
    offline: false, latency: 0, downloadThroughput: -1, uploadThroughput: -1,
  })
  ws.close()
}

main().catch((err) => {
  console.error('probe failed:', err.message)
  process.exit(1)
})
