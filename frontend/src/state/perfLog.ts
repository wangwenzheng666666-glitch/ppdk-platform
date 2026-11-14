/**
 * Latency evidence.
 *
 * Two different numbers matter and they must not be confused:
 *
 *   ack        tap -> the screen visibly reacts.  This is what the assignment's
 *              "<100 ms feedback" requirement is about, and it must not wait
 *              for the network.
 *   roundTrip  tap -> the graded result arrives from the server.  This does
 *              include the request, so it is reported separately and is not
 *              used to claim the 100 ms budget.
 */

export const BUDGET_MS = 100

export interface Sample {
  ms: number
  at: number
  audioMs: number | null
}

const MAX = 60
let samples: Sample[] = []
let lastRoundTrip: number | null = null
const listeners = new Set<() => void>()

function notify(): void {
  listeners.forEach((fn) => fn())
}

export function recordAck(ms: number, audioMs: number | null): void {
  samples = [{ ms, at: Date.now(), audioMs }, ...samples].slice(0, MAX)
  notify()
}

export function recordRoundTrip(ms: number): void {
  lastRoundTrip = ms
  notify()
}

export function getSamples(): Sample[] {
  return samples
}

export function getLastRoundTrip(): number | null {
  return lastRoundTrip
}

export function subscribe(fn: () => void): () => void {
  listeners.add(fn)
  return () => listeners.delete(fn)
}

export function clearSamples(): void {
  samples = []
  lastRoundTrip = null
  notify()
}

export interface Stats {
  count: number
  last: number | null
  median: number | null
  p95: number | null
  max: number | null
  withinBudget: number | null
}

export function stats(): Stats {
  if (samples.length === 0) {
    return { count: 0, last: null, median: null, p95: null, max: null, withinBudget: null }
  }
  const values = samples.map((s) => s.ms).sort((a, b) => a - b)
  const at = (q: number) => values[Math.min(values.length - 1, Math.floor(q * values.length))]
  const within = values.filter((v) => v <= BUDGET_MS).length
  return {
    count: values.length,
    last: samples[0].ms,
    median: at(0.5),
    p95: at(0.95),
    max: values[values.length - 1],
    withinBudget: (within / values.length) * 100,
  }
}

/**
 * Record the time from the tap handler to the frame that shows the reaction.
 * `requestAnimationFrame` fires after the browser has painted, so this is the
 * delay the child actually experiences for the acknowledgement.
 */
export function measureAck(t0: number, audioMs: number | null): void {
  requestAnimationFrame(() => recordAck(performance.now() - t0, audioMs))
}
