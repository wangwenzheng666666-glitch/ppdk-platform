/**
 * Evidence panel.
 *
 * This is what the group reads out in the demonstration video: the measured
 * acknowledgement latency against the 100 ms budget, the server round trip,
 * the offline queue depth and the audio engine state.  It stays on screen so
 * the evidence cannot be a one-off screenshot.
 */

import { useEffect, useState } from 'react'
import {
  BUDGET_MS,
  clearSamples,
  getLastRoundTrip,
  getSamples,
  stats,
  subscribe,
} from '../state/perfLog'

interface Props {
  online: boolean
  pending: number
  audioReady: boolean
}

const ms = (v: number | null): string => (v === null ? '—' : `${v.toFixed(1)} ms`)

export function PerfPanel({ online, pending, audioReady }: Props) {
  const [, force] = useState(0)
  useEffect(() => subscribe(() => force((n) => n + 1)), [])

  const s = stats()
  const rt = getLastRoundTrip()
  const samples = getSamples().slice(0, 6)
  const pass = s.withinBudget !== null && s.withinBudget >= 95

  return (
    <details className="dev">
      <summary>
        Evidence — tap→paint {ms(s.p95)} p95 / budget {BUDGET_MS} ms{' '}
        {s.count === 0 ? '(tap an answer)' : pass ? '✓ met' : '✗ miss'}
      </summary>

      <table>
        <tbody>
          <tr>
            <th>samples</th>
            <td className="mono">{s.count}</td>
            <th>within budget</th>
            <td className="mono">
              {s.withinBudget === null ? '—' : `${s.withinBudget.toFixed(1)} %`}
            </td>
          </tr>
          <tr>
            <th>last</th>
            <td className="mono">{ms(s.last)}</td>
            <th>median</th>
            <td className="mono">{ms(s.median)}</td>
          </tr>
          <tr>
            <th>p95</th>
            <td className="mono">{ms(s.p95)}</td>
            <th>max</th>
            <td className="mono">{ms(s.max)}</td>
          </tr>
          <tr>
            <th>server round trip</th>
            <td className="mono">{ms(rt)}</td>
            <th>queued</th>
            <td className="mono">{pending}</td>
          </tr>
          <tr>
            <th>network</th>
            <td className="mono">{online ? 'online' : 'offline'}</td>
            <th>audio</th>
            <td className="mono">{audioReady ? 'running' : 'idle (tap first)'}</td>
          </tr>
        </tbody>
      </table>

      <div style={{ marginTop: 8 }}>
        <button
          style={{ minHeight: 44, minWidth: 44, padding: '6px 14px', fontSize: 15 }}
          onClick={() => clearSamples()}
        >
          reset measurements
        </button>
      </div>

      {samples.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>tap → painted</th>
              <th>audio scheduled</th>
            </tr>
          </thead>
          <tbody>
            {samples.map((sample, i) => (
              <tr key={sample.at + '-' + i}>
                <td className="mono">{i + 1}</td>
                <td className="mono">{sample.ms.toFixed(1)} ms</td>
                <td className="mono">
                  {sample.audioMs === null ? '—' : `${sample.audioMs.toFixed(2)} ms`}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </details>
  )
}
