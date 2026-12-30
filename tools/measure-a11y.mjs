/**
 * Measured accessibility evidence.
 *
 * The unit tests assert the stylesheet; this asserts what the browser actually
 * rendered. It opens the real app in a headless browser, measures every
 * interactive element's box and computes the WCAG contrast of the text that is
 * on screen, then writes a small report.
 *
 * Usage: node tools/measure-a11y.mjs   (needs the app running + Edge on :9222)
 */

import { writeFileSync, mkdirSync } from 'node:fs'

const CDP = process.env.CDP ?? 'http://127.0.0.1:9222'
const APP = process.env.APP ?? 'http://127.0.0.1:5173/'
const OUT = process.env.OUT ?? 'evidence'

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

/** Runs inside the page. */
const MEASURE = `(() => {
  const lum = (rgb) => {
    const [r, g, b] = rgb.map(v => {
      const c = v / 255;
      return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const parse = (s) => {
    const m = s.match(/rgba?\\(([^)]+)\\)/);
    if (!m) return [255, 255, 255];
    return m[1].split(',').slice(0, 3).map(Number);
  };
  const ratio = (fg, bg) => {
    const a = lum(parse(fg)), b = lum(parse(bg));
    const hi = Math.max(a, b), lo = Math.min(a, b);
    return (hi + 0.05) / (lo + 0.05);
  };
  // walk up until an opaque background is found
  const bgOf = (el) => {
    let node = el;
    while (node) {
      const bg = getComputedStyle(node).backgroundColor;
      if (bg && !bg.includes('rgba(0, 0, 0, 0)') && bg !== 'transparent') return bg;
      node = node.parentElement;
    }
    return 'rgb(255,255,255)';
  };

  const buttons = [...document.querySelectorAll('button')].map(b => {
    const r = b.getBoundingClientRect();
    return {
      label: (b.textContent || b.getAttribute('aria-label') || '').trim().slice(0, 28),
      w: Math.round(r.width),
      h: Math.round(r.height),
      visible: r.width > 0 && r.height > 0,
    };
  }).filter(b => b.visible);

  const texts = [...document.querySelectorAll('.prompt, .title, .subtitle, .feedback, .badge, .skill, .name')]
    .map(el => {
      const cs = getComputedStyle(el);
      return {
        what: (el.className || '').toString().split(' ')[0] || el.tagName,
        ratio: Math.round(ratio(cs.color, bgOf(el)) * 100) / 100,
        size: parseFloat(cs.fontSize),
      };
    });

  const smallest = buttons.reduce((m, b) => Math.min(m, Math.min(b.w, b.h)), Infinity);

  return {
    viewport: { w: innerWidth, h: innerHeight },
    buttonCount: buttons.length,
    buttons: buttons.sort((a, b) => (a.w * a.h) - (b.w * b.h)).slice(0, 12),
    smallestTarget: smallest,
    texts,
  };
})()`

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

  const signIn = await evaluate(ws, MEASURE)
  await clickByText(ws, 'Adi')
  await sleep(1600)
  await clickByText(ws, 'Count the apples')
  await sleep(2000)

  const activity = await evaluate(ws, MEASURE)

  // trigger a feedback bar so its contrast is measured too
  await evaluate(ws, `document.querySelectorAll('button.choice')[1]?.click()`)
  await sleep(1400)
  const withFeedback = await evaluate(ws, MEASURE)

  const report = { signIn, activity, withFeedback }

  console.log('=== measured in the browser (1280x900) ===')
  for (const [screen, data] of Object.entries(report)) {
    console.log(`\n-- ${screen} --`)
    console.log(`interactive elements: ${data.buttonCount}`)
    console.log(`smallest target: ${data.smallestTarget} px  (guidance 44-48 px)`)
    console.log('smallest boxes:')
    for (const b of data.buttons.slice(0, 5)) {
      console.log(`   ${b.w}x${b.h}  ${JSON.stringify(b.label)}`)
    }
    console.log('text contrast:')
    for (const t of data.texts) {
      let level
      if (t.ratio >= 7) level = 'AAA'
      else if (t.ratio >= 4.5) level = 'AA'
      else if (t.ratio >= 3) level = 'AA-large only'
      else level = 'FAIL'
      console.log(`   ${String(t.what).padEnd(14)} ${t.size.toFixed(0)}px  ${t.ratio.toFixed(2)}:1  ${level}`)
    }
  }

  writeFileSync(`${OUT}/a11y-measured.json`, JSON.stringify(report, null, 2))
  console.log(`\nwrote ${OUT}/a11y-measured.json`)

  ws.close()
}

main().catch((err) => {
  console.error('measure failed:', err.message)
  process.exit(1)
})
