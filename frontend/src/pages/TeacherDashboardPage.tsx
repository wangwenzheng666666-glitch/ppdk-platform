import { useEffect, useState } from 'react'
import type { ApiClient } from '../api/client'
import type { ChildRow } from '../api/types'

interface Props {
  client: ApiClient
  onExit: () => void
}

export function TeacherDashboardPage({ client, onExit }: Props) {
  const [rows, setRows] = useState<ChildRow[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    client
      .dashboardChildren()
      .then(setRows)
      .catch(() => setError('Only a teacher account can open the dashboard.'))
  }, [client])

  return (
    <div className="screen">
      <div className="topbar">
        <button onClick={onExit}>← Back</button>
        <h1 className="title" style={{ fontSize: 32 }}>
          Teacher dashboard
        </h1>
        <span />
      </div>

      {error && <div className="feedback wrong">{error}</div>}

      {!error && (
        <div className="card">
          <table>
            <thead>
              <tr>
                <th>Child</th>
                <th>Points</th>
                <th>Solved</th>
                <th>Per activity</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.child_id}>
                  <td style={{ fontWeight: 700 }}>{row.name}</td>
                  <td className="mono">{row.points}</td>
                  <td className="mono">{row.solved_items}</td>
                  <td className="mono">
                    {Object.entries(row.per_lesson).length === 0
                      ? '—'
                      : Object.entries(row.per_lesson)
                          .map(([id, v]) => `${id} ${v.solved}/${v.attempted}`)
                          .join(' · ')}
                  </td>
                </tr>
              ))}
              {rows.length === 0 && (
                <tr>
                  <td colSpan={4} className="muted">
                    No activity recorded yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      <p className="muted" style={{ marginTop: 'auto' }}>
        Data comes from the backend database; this page is read-only in the prototype.
      </p>
    </div>
  )
}
