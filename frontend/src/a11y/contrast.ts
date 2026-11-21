/**
 * WCAG 2.1 contrast helpers.
 *
 * Accessibility is one of the four demonstrated quality attributes, so the
 * palette is not chosen by eye: every foreground/background pair used in the
 * UI is checked here and asserted in `contrast.test.ts`.
 */

function channel(value: number): number {
  const c = value / 255
  return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4)
}

export function parseHex(hex: string): [number, number, number] {
  const clean = hex.replace('#', '').trim()
  if (clean.length !== 6) {
    throw new Error(`expected #rrggbb, got ${hex}`)
  }
  return [
    parseInt(clean.slice(0, 2), 16),
    parseInt(clean.slice(2, 4), 16),
    parseInt(clean.slice(4, 6), 16),
  ]
}

export function relativeLuminance(hex: string): number {
  const [r, g, b] = parseHex(hex).map(channel)
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

/** Ratio in the range 1..21, as defined by WCAG 2.1. */
export function contrastRatio(foreground: string, background: string): number {
  const a = relativeLuminance(foreground)
  const b = relativeLuminance(background)
  const lighter = Math.max(a, b)
  const darker = Math.min(a, b)
  return (lighter + 0.05) / (darker + 0.05)
}

export function meetsAA(ratio: number, largeText = false): boolean {
  return ratio >= (largeText ? 3.0 : 4.5)
}

export function meetsAAA(ratio: number, largeText = false): boolean {
  return ratio >= (largeText ? 4.5 : 7.0)
}

/** The palette actually used by the app, exported so tests can verify it. */
export const PALETTE = {
  background: '#fffdf7',
  surface: '#ffffff',
  ink: '#12181f',
  inkMuted: '#474f59',
  primary: '#10457a',
  primaryInk: '#ffffff',
  success: '#0f6b3f',
  successInk: '#ffffff',
  hint: '#8a4708',
  hintInk: '#ffffff',
  focus: '#b45309',
  surfaceSunken: '#f6f2e8',
} as const

export const CONTRAST_PAIRS: Array<{
  name: string
  fg: string
  bg: string
  large?: boolean
}> = [
  { name: 'body text on page', fg: PALETTE.ink, bg: PALETTE.background },
  { name: 'body text on card', fg: PALETTE.ink, bg: PALETTE.surface },
  { name: 'muted text on page', fg: PALETTE.inkMuted, bg: PALETTE.background },
  { name: 'muted text on sunken panel', fg: PALETTE.inkMuted, bg: PALETTE.surfaceSunken },
  { name: 'button label on primary', fg: PALETTE.primaryInk, bg: PALETTE.primary },
  { name: 'success label', fg: PALETTE.successInk, bg: PALETTE.success, large: true },
  { name: 'hint label', fg: PALETTE.hintInk, bg: PALETTE.hint, large: true },
]
