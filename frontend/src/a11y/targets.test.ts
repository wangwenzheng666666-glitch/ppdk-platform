/**
 * Touch-target evidence.
 *
 * Guidance for adults is 44-48 px.  Children with motor-control differences
 * need considerably larger targets, so this test reads the real stylesheet and
 * enforces the numbers rather than trusting the CSS by eye.
 */

import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'

// vitest runs with the frontend package as cwd
const css = readFileSync(resolve(process.cwd(), 'src/styles.css'), 'utf8')

function cssVar(name: string): number {
  const match = new RegExp(`--${name}:\\s*(\\d+)px`).exec(css)
  if (!match) throw new Error(`--${name} not found in styles.css`)
  return Number(match[1])
}

function blockOf(selector: string): string {
  const index = css.indexOf(selector + ' {')
  if (index === -1) throw new Error(`selector ${selector} not found`)
  return css.slice(index, css.indexOf('}', index))
}

describe('touch targets', () => {
  it('default target is at least double the adult guideline', () => {
    const target = cssVar('target')
    expect(target).toBeGreaterThanOrEqual(96)
    expect(target).toBeGreaterThanOrEqual(48 * 2)
  })

  it('plain buttons inherit the large target', () => {
    const button = blockOf('button')
    expect(button).toMatch(/min-height:\s*var\(--target\)/)
    expect(button).toMatch(/min-width:\s*var\(--target\)/)
  })

  it('answer choices are noticeably larger than baseline targets', () => {
    const choice = blockOf('.choice')
    const height = Number(/min-height:\s*(\d+)px/.exec(choice)?.[1])
    expect(height).toBeGreaterThanOrEqual(140)
    expect(height).toBeGreaterThan(cssVar('target'))
  })

  /**
   * A selector-specific rule can quietly shrink a control below the baseline,
   * which is what happened to the speaker button during a redesign. Any
   * `min-height`/`min-width` in this stylesheet that applies to buttons must
   * therefore stay at or above the WCAG floor of 44 px, and child-facing
   * controls must stay at or above the app's own 96 px floor.
   */
  it('no rule shrinks a control below the WCAG floor', () => {
    const offenders: string[] = []
    for (const match of css.matchAll(/min-(?:height|width):\s*(\d+)px/g)) {
      if (Number(match[1]) < 44) offenders.push(match[0])
    }
    expect(offenders).toEqual([])
  })

  it('the speaker button is a full-size target for a child', () => {
    const speaker = blockOf('.prompt-row button')
    // accepts either a literal size or var(--target)
    const size = (prop: 'height' | 'width'): number => {
      const m = new RegExp(`min-${prop}:\\s*(?:(\\d+)px|var\\(--target\\))`).exec(speaker)
      if (!m) throw new Error(`min-${prop} not found on .prompt-row button`)
      return m[1] ? Number(m[1]) : cssVar('target')
    }
    expect(size('height')).toBeGreaterThanOrEqual(96)
    expect(size('width')).toBeGreaterThanOrEqual(96)
  })

  it('removes the 300 ms double-tap delay on touch devices', () => {
    expect(css).toMatch(/touch-action:\s*manipulation/)
  })

  it('keeps a visible focus ring for keyboard and switch access', () => {
    expect(css).toMatch(/:focus-visible/)
    expect(css).toMatch(/outline:\s*\d+px solid/)
  })

  it('respects the reduced-motion preference', () => {
    expect(css).toMatch(/prefers-reduced-motion/)
  })
})
