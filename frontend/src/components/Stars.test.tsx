import { describe, expect, it } from 'vitest'
import { renderToString } from 'react-dom/server'
import { Stars } from './Stars'

/** Strip the markup React inserts between text nodes. */
const text = (html: string) => html.replace(/<[^>]*>/g, '').replace(/<!--.*?-->/g, '')

describe('Star row', () => {
  it('shows nothing but the total at zero', () => {
    const html = text(renderToString(<Stars points={0} />))
    expect(html).not.toContain('\u2605') // no filled stars
    expect(html).toContain('0')
  })

  it('turns ten points into one star', () => {
    const html = text(renderToString(<Stars points={10} />))
    expect((html.match(/\u2605/g) ?? []).length).toBe(1)
    expect(html).toContain('10')
  })

  it('rounds down, so a part star is not given away', () => {
    const html = text(renderToString(<Stars points={19} />))
    expect((html.match(/\u2605/g) ?? []).length).toBe(1)
    expect(html).toContain('19')
  })

  it('caps the row and shows the overflow as a number', () => {
    const html = text(renderToString(<Stars points={250} max={12} />))
    expect((html.match(/\u2605/g) ?? []).length).toBe(12)
    expect(html).toContain('+13')
    expect(html).toContain('250')
  })

  it('always states the number for a screen reader', () => {
    const html = renderToString(<Stars points={80} />)
    expect(html).toContain('aria-label="80 points"')
  })
})
