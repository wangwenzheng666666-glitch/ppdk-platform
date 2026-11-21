import { useEffect, useState } from 'react'
import type { ApiClient } from '../api/client'
import type { ChildRow, LessonSummary, SummaryReport } from '../api/types'

interface Props {
  client: ApiClient
  onExit: () => void
}

const selectStyle: React.CSSProperties = {
  minHeight: 64,
  padding: '10px 14px',
  fontSize: 19,
  borderRadius: 16,
  border: '2px solid var(--border)',
  background: 'var(--surface)',
  color: 'var(--ink)',
  fontFamily: 'inherit',
}

const inputStyle: React.CSSProperties = {
  ...selectStyle,
  width: '100%',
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
  const [lessons, setLessons] = useState<LessonSummary[]>([])
  const [report, setReport] = useState<SummaryReport | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  // forms
  const [assignChild, setAssignChild] = useState('')
  const [assignLesson, setAssignLesson] = useState('')
  const [assignNote, setAssignNote] = useState('')
  const [rewardChild, setRewardChild] = useState('')
  const [rewardPoints, setRewardPoints] = useState('5')
  const [rewardReason, setRewardReason] = useState('')
  const [busy, setBusy] = useState(false)

  async function refresh() {
    setLoading(true)
    try {
      const [children, catalogue, summary] = await Promise.all([
        client.dashboardChildren(),
        client.listLessons(),
        client.summaryReport(),
      ])
      setRows(children)
      setLessons(catalogue)
      setReport(summary)
      setError(null)
      setAssignChild((prev) => prev || children[0]?.child_id || '')
      setAssignLesson((prev) => prev || catalogue[0]?.lesson_id || '')
      setRewardChild((prev) => prev || children[0]?.child_id || '')
    } catch {
      setError('Only a teacher account can open the dashboard.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void refresh()
    const id = window.setInterval(() => void refresh(), 5000)
    return () => window.clearInterval(id)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [client])

  async function submitAssign(e: React.FormEvent) {
    e.preventDefault()
    if (!assignChild || !assignLesson || busy) return
    setBusy(true)
    setNotice(null)
    try {
      const created = await client.assignTask(
        assignChild,
        assignLesson,
        assignNote.trim() || undefined,
      )
      const name = rows.find((r) => r.child_id === assignChild)?.name ?? assignChild
      setNotice(`Assigned “${created.lesson_title}” to ${name}.`)
      setAssignNote('')
      await refresh()
    } catch {
      setError('Could not assign that task.')
    } finally {
      setBusy(false)
    }
  }

  async function submitReward(e: React.FormEvent) {
    e.preventDefault()
    if (!rewardChild || !rewardReason.trim() || busy) return
    const points = Number(rewardPoints)
    if (!Number.isFinite(points) || points === 0) {
      setError('Points must be a non-zero number.')
      return
    }
    setBusy(true)
    setNotice(null)
    try {
      const result = await client.awardReward(
        rewardChild,
        points,
        rewardReason.trim(),
      )
      const name = rows.find((r) => r.child_id === rewardChild)?.name ?? rewardChild
      setNotice(
        `Gave ${points > 0 ? '+' : ''}${points} points to ${name} (total ${result.reward_total}).`,
      )
      setRewardReason('')
      await refresh()
    } catch {
      setError('Could not give that reward.')
    } finally {
      setBusy(false)
    }
  }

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
      {notice && <div className="feedback">{notice}</div>}

      {/* ---------------- overview ---------------- */}
      <div className="card">
        <h2 style={{ marginTop: 0, fontSize: 20, letterSpacing: '0.04em' }}>
          CHILDREN
        </h2>
        <table>
          <thead>
            <tr>
              <th>Child</th>
              <th>Points</th>
              <th style={{ width: '26%' }}>Completion</th>
              <th>Tasks</th>
              <th>Per activity</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.child_id}>
                <td style={{ fontWeight: 700 }}>{row.name}</td>
                <td className="mono">{row.points}</td>
                <td>
                  <Bar
                    percent={row.percent}
                    label={`${row.solved_items} of ${row.total_items} (${row.percent}%)`}
                  />
                </td>
                <td className="mono">
                  {row.assigned_count === 0
                    ? '\u2014'
                    : `${row.assigned_completed}/${row.assigned_count} done`}
                </td>
                <td className="mono" style={{ fontSize: 15 }}>
                  {Object.entries(row.per_lesson)
                    .map(([id, v]) => `${id} ${v.solved}/${v.total}`)
                    .join('  \u00b7  ')}
                </td>
              </tr>
            ))}
            {rows.length === 0 && (
              <tr>
                <td colSpan={5} className="muted">
                  No children found.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* ---------------- assign + reward ---------------- */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))',
          gap: 20,
        }}
      >
        <form className="card" onSubmit={submitAssign}>
          <h2 style={{ marginTop: 0, fontSize: 20, letterSpacing: '0.04em' }}>
            SET A TASK
          </h2>
          <div style={{ display: 'grid', gap: 12 }}>
            <label style={{ display: 'grid', gap: 6 }}>
              <span className="subtitle">Child</span>
              <select
                style={selectStyle}
                value={assignChild}
                onChange={(e) => setAssignChild(e.target.value)}
              >
                {rows.map((r) => (
                  <option key={r.child_id} value={r.child_id}>
                    {r.name}
                  </option>
                ))}
              </select>
            </label>
            <label style={{ display: 'grid', gap: 6 }}>
              <span className="subtitle">Activity</span>
              <select
                style={selectStyle}
                value={assignLesson}
                onChange={(e) => setAssignLesson(e.target.value)}
              >
                {lessons.map((l) => (
                  <option key={l.lesson_id} value={l.lesson_id}>
                    {l.title} ({l.item_count} questions)
                  </option>
                ))}
              </select>
            </label>
            <label style={{ display: 'grid', gap: 6 }}>
              <span className="subtitle">Note (optional)</span>
              <input
                style={inputStyle}
                value={assignNote}
                onChange={(e) => setAssignNote(e.target.value)}
                placeholder="Practise before Friday"
              />
            </label>
            <button type="submit" className="primary" disabled={busy}>
              Assign task
            </button>
          </div>
        </form>

        <form className="card" onSubmit={submitReward}>
          <h2 style={{ marginTop: 0, fontSize: 20, letterSpacing: '0.04em' }}>
            GIVE A REWARD
          </h2>
          <div style={{ display: 'grid', gap: 12 }}>
            <label style={{ display: 'grid', gap: 6 }}>
              <span className="subtitle">Child</span>
              <select
                style={selectStyle}
                value={rewardChild}
                onChange={(e) => setRewardChild(e.target.value)}
              >
                {rows.map((r) => (
                  <option key={r.child_id} value={r.child_id}>
                    {r.name}
                  </option>
                ))}
              </select>
            </label>
            <label style={{ display: 'grid', gap: 6 }}>
              <span className="subtitle">Points (negative to deduct)</span>
              <input
                style={inputStyle}
                type="number"
                value={rewardPoints}
                onChange={(e) => setRewardPoints(e.target.value)}
              />
            </label>
            <label style={{ display: 'grid', gap: 6 }}>
              <span className="subtitle">Reason (required)</span>
              <input
                style={inputStyle}
                value={rewardReason}
                onChange={(e) => setRewardReason(e.target.value)}
                placeholder="Great effort this week"
                required
              />
            </label>
            <button
              type="submit"
              className="primary"
              disabled={busy || !rewardReason.trim()}
            >
              Give reward
            </button>
          </div>
        </form>
      </div>

      {/* ---------------- reports ---------------- */}
      <div className="card">
        <h2 style={{ marginTop: 0, fontSize: 20, letterSpacing: '0.04em' }}>
          REPORTS
        </h2>

        {report && (
          <p className="muted" style={{ marginTop: 0 }}>
            {report.totals.children} children · {report.totals.assignments} tasks
            set · {report.totals.completed_assignments} completed ·{' '}
            {report.totals.points_awarded} points awarded in total
          </p>
        )}

        <h3 style={{ fontSize: 17, marginBottom: 6 }}>Tasks</h3>
        {report && report.assignments.length > 0 ? (
          <table>
            <thead>
              <tr>
                <th>Child</th>
                <th>Activity</th>
                <th>Progress</th>
                <th>Status</th>
                <th>Note</th>
              </tr>
            </thead>
            <tbody>
              {report.assignments.map((a) => (
                <tr key={a.assignment_id}>
                  <td>{rows.find((r) => r.child_id === a.child_id)?.name ?? a.child_id}</td>
                  <td>{a.lesson_title}</td>
                  <td className="mono">
                    {a.solved}/{a.total} ({a.percent}%)
                  </td>
                  <td>{a.status.replace('_', ' ')}</td>
                  <td className="muted">{a.note ?? '\u2014'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p className="muted">No tasks set yet.</p>
        )}

        <h3 style={{ fontSize: 17, margin: '18px 0 6px' }}>Recent rewards given</h3>
        {report && report.recent_rewards.length > 0 ? (
          <table>
            <thead>
              <tr>
                <th>Child</th>
                <th>Points</th>
                <th>Reason</th>
                <th>By</th>
                <th>When</th>
              </tr>
            </thead>
            <tbody>
              {report.recent_rewards.map((e, i) => (
                <tr key={`${e.awarded_at}-${i}`}>
                  <td>{rows.find((r) => r.child_id === e.child_id)?.name ?? e.child_id}</td>
                  <td className="mono">{e.points > 0 ? `+${e.points}` : e.points}</td>
                  <td>{e.reason}</td>
                  <td className="muted">{e.awarded_by}</td>
                  <td className="mono" style={{ fontSize: 15 }}>
                    {e.awarded_at}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p className="muted">No manual rewards given yet.</p>
        )}
      </div>

      <p className="muted" style={{ marginTop: 'auto' }}>
        Completion counts questions answered correctly against the number of
        questions in each activity. The page refreshes every five seconds, so
        answers submitted on a tablet — including ones queued offline — appear
        here without a reload.
      </p>
    </div>
  )
}
