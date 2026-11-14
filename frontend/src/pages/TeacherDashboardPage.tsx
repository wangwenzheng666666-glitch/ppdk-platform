import { useEffect, useState } from 'react'
import type { ApiClient } from '../api/client'
import type { ChildRow } from '../api/types'

interface Props {
  client: ApiClient
  onExit: () => void
}

/** A completion bar that also states the numbers, never colour alone. */
function Bar({ percent, label }: { percent: number; label: string }) {
  const pct = Math.max(0, Math.min(100, percent))
  return (
    <div>
      <div
        style={{
          height: 14,
          borderRadius: 999,
          background: '#e6e2d8',
          overflow: 'hidden',
          minWidth: 120,
        }}
        role="progressbar"
        aria-valuenow={pct}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={label}
      >
        <div
          style={{
            width: `${pct}%`,
            height: '100%',
            background: pct === 100 ? 'var(--success)' : 'var(--primary)',
          }}
        />
      </div>
      <span className="muted" style={{ fontSize: 15 }}>
        {label}
      </span>
    </div>
  )
}

export function TeacherDashboardPage({ client, onExit }: Props) {
  const [rows, setRows] = useState<ChildRow[]>([])
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  async function refresh() {
    setLoading(true)
    try {
      setRows(await client.dashboardChildren())
      setError(null)
    } catch {
      setError('Only a teacher account can open the dashboard.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void refresh()
    // progress arrives while the teacher is looking at this page
    const id = window.setInterval(() => void refresh(), 5000)
    return () => window.clearInterval(id)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [client])

  return (
    <div className="screen">
      <div className="topbar">
        <button onClick={onExit}>{'\u2190'} Back</button>
        <h1 className="title" style={{ fontSize: 32 }}>
          Teacher dashboard
        </h1>
        <button onClick={() => void refresh()} disabled={loading}>
          {loading ? 'Refreshing…' : '\u21bb Refresh'}
        </button>
      </div>

      {error && <div className="feedback wrong">{error}</div>}

      {!error && (
        <div className="card">
          <table>
            <thead>
              <tr>
                <th>Child</th>
                <th>Points</th>
                <th style={{ width: '30%' }}>Completion</th>
                <th>Per activity</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => {
                const lessons = Object.entries(row.per_lesson)
                return (
                  <tr key={row.child_id}>
                    <td style={{ fontWeight: 700 }}>{row.name}</td>
                    <td className="mono">{row.points}</td>
                    <td>
                      <Bar
                        percent={row.percent}
                        label={`${row.solved_items} of ${row.total_items} (${row.percent}%)`}
                      />
                    </td>
                    <td className="mono" style={{ fontSize: 16 }}>
                      {lessons.length === 0
                        ? '\u2014'
                        : lessons
                            .map(
                              ([id, v]) =>
                                `${id} ${v.solved}/${v.total} (${v.percent}%)`,
                            )
                            .join('  \u00b7  ')}
                    </td>
                  </tr>
                )
              })}
              {rows.length === 0 && (
                <tr>
                  <td colSpan={4} className="muted">
                    No children found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      <p className="muted" style={{ marginTop: 'auto' }}>
        Completion counts the questions a child has answered correctly against
        the number of questions in each activity. The page refreshes every five
        seconds, so answers submitted on a tablet — including ones that were
        queued offline — appear here without a reload.
      </p>
    </div>
  )
}
