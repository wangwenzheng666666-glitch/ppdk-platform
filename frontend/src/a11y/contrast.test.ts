/**
 * Accessibility evidence: every colour pair used by the UI is checked against
 * the WCAG 2.1 thresholds instead of being eyeballed.
 */

import { describe, expect, it } from 'vitest'
import {
  CONTRAST_PAIRS,
  PALETTE,
  contrastRatio,
  meetsAA,
  meetsAAA,
  parseHex,
  relativeLuminance,
} from './contrast'

describe('contrast maths', () => {
  it('gives 21:1 for black on white', () => {
    expect(contrastRatio('#000000', '#ffffff')).toBeCloseTo(21, 1)
  })

  it('gives 1:1 for a colour against itself', () => {
    expect(contrastRatio(PALETTE.ink, PALETTE.ink)).toBeCloseTo(1, 5)
  })

  it('is symmetric regardless of argument order', () => {
    const a = contrastRatio(PALETTE.primary, PALETTE.background)
    const b = contrastRatio(PALETTE.background, PALETTE.primary)
    expect(a).toBeCloseTo(b, 10)
  })

  it('rejects a malformed hex value', () => {
    expect(() => parseHex('#fff')).toThrow()
  })

  it('computes relative luminance between 0 and 1', () => {
    for (const hex of Object.values(PALETTE)) {
      const l = relativeLuminance(hex)
      expect(l).toBeGreaterThanOrEqual(0)
      expect(l).toBeLessThanOrEqual(1)
    }
  })
})

describe('the palette actually used by the app', () => {
  it.each(CONTRAST_PAIRS)('$name meets WCAG AA', ({ fg, bg, large }) => {
    const ratio = contrastRatio(fg, bg)
    expect(meetsAA(ratio, large)).toBe(true)
  })

  it('body text reaches AAA, which matters on a bright classroom screen', () => {
    expect(meetsAAA(contrastRatio(PALETTE.ink, PALETTE.background))).toBe(true)
    expect(meetsAAA(contrastRatio(PALETTE.ink, PALETTE.surface))).toBe(true)
  })

  it('button labels reach AAA', () => {
    expect(
      meetsAAA(contrastRatio(PALETTE.primaryInk, PALETTE.primary)),
    ).toBe(true)
  })
})
