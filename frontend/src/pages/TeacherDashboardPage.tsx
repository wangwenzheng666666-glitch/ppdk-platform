import { useEffect, useState } from 'react'
import type { ApiClient } from '../api/client'
import type {
  BankQuestion,
  ChildReport,
  ChildRow,
  SummaryReport,
  TestView,
} from '../api/types'
import { avatarSrc } from '../avatar'

interface Props {
  client: ApiClient
  onExit: () => void
}

type Tab = 'children' | 'tests' | 'rewards' | 'reports'

/** A completion bar that also states the numbers, never colour alone. */
function Bar({ percent, label }: { percent: number; label: string }) {
  const pct = Math.max(0, Math.min(100, percent))
  return (
    <div style={{ minWidth: 130 }}>
      <div
        style={{
          height: 10,
          borderRadius: 999,
          background: 'var(--surface-sunken)',
          overflow: 'hidden',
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
            borderRadius: 999,
            background: pct === 100 ? 'var(--success)' : 'var(--primary)',
            transition: 'width 220ms ease',
          }}
        />
      </div>
      <span className="muted" style={{ fontSize: 14 }}>
        {label}
      </span>
    </div>
  )
}

function Stat({ value, label }: { value: string | number; label: string }) {
  return (
    <div className="stat">
      <div className="value">{value}</div>
      <div className="label">{label}</div>
    </div>
  )
}

export function TeacherDashboardPage({ client, onExit }: Props) {
  const [rows, setRows] = useState<ChildRow[]>([])
  const [bank, setBank] = useState<BankQuestion[]>([])
  const [tests, setTests] = useState<TestView[]>([])
  const [report, setReport] = useState<SummaryReport | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [tab, setTab] = useState<Tab>('children')

  // a test being put together
  const [testTitle, setTestTitle] = useState('')
  const [pickedQuestions, setPickedQuestions] = useState<string[]>([])
  const [pickedChildren, setPickedChildren] = useState<string[]>([])

  // reward form
  const [rewardChild, setRewardChild] = useState('')
  const [rewardPoints, setRewardPoints] = useState('5')
  const [rewardReason, setRewardReason] = useState('')

  // per-child record and the data reset
  const [detail, setDetail] = useState<ChildReport | null>(null)
  const [resetScope, setResetScope] = useState('all')
  const [confirmingReset, setConfirmingReset] = useState(false)

  async function refresh() {
    setLoading(true)
    try {
      const [children, summary, questions] = await Promise.all([
        client.dashboardChildren(),
        client.summaryReport(),
        client.bank(),
      ])
      setRows(children)
      setReport(summary)
      setBank(questions)
      setTests(summary.tests)
      setError(null)
      setRewardChild((prev) => prev || children[0]?.child_id || '')
      setTestTitle((prev) => prev || `Test ${summary.tests.length + 1}`)
    } catch (err) {
      const status = (err as { status?: number }).status
      if (status === 403) {
        setError('This account is not a teacher, so the dashboard is not available.')
      } else if (status === 401) {
        setError('Your session has expired. Sign in again.')
      } else {
        setError('Cannot reach the server. Check it is running, then press Refresh.')
      }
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

  function toggle(list: string[], value: string): string[] {
    return list.includes(value)
      ? list.filter((v) => v !== value)
      : [...list, value]
  }

  async function sendTest(e: React.FormEvent) {
    e.preventDefault()
    if (busy) return
    if (pickedQuestions.length === 0) {
      setError('Choose at least one question.')
      return
    }
    if (pickedChildren.length === 0) {
      setError('Choose at least one child.')
      return
    }
    setBusy(true)
    setError(null)
    setNotice(null)
    try {
      const created = await client.createTest({
        title: testTitle.trim() || 'Test',
        question_ids: pickedQuestions,
        child_ids: pickedChildren,
      })
      setNotice(
        `Sent “${created.title}” (${created.question_count} questions) to ` +
          `${created.recipients.length} ${created.recipients.length === 1 ? 'child' : 'children'}.`,
      )
      setPickedQuestions([])
      setPickedChildren([])
      setTestTitle('')
      await refresh()
    } catch (err) {
      const status = (err as { status?: number }).status
      setError(
        status === 422
          ? 'That test could not be created: check the questions.'
          : 'Could not send that test.',
      )
    } finally {
      setBusy(false)
    }
  }

  async function recall(testId: string, childId: string) {
    setError(null)
    try {
      await client.recallTest(testId, childId)
      const name = rows.find((r) => r.child_id === childId)?.name ?? childId
      setNotice(`Recalled the test from ${name}.`)
      await refresh()
    } catch {
      setError('Could not recall that test.')
    }
  }

  async function removeTest(testId: string) {
    setError(null)
    try {
      await client.deleteTest(testId)
      setNotice('Test deleted.')
      await refresh()
    } catch {
      setError('Could not delete that test.')
    }
  }

  async function submitReward(e: React.FormEvent) {
    e.preventDefault()
    if (!rewardChild || !rewardReason.trim() || busy) return
    const points = Number(rewardPoints)
    if (!Number.isFinite(points) || points < 1) {
      setError('Enter a whole number of points between 1 and 100.')
      return
    }
    setBusy(true)
    setNotice(null)
    try {
      const result = await client.awardReward(rewardChild, points, rewardReason.trim())
      const name = rows.find((r) => r.child_id === rewardChild)?.name ?? rewardChild
      setNotice(`Gave +${points} to ${name} (total ${result.reward_total}).`)
      setRewardReason('')
      await refresh()
    } catch {
      setError('Could not give that reward.')
    } finally {
      setBusy(false)
    }
  }

  async function openDetail(childId: string) {
    setNotice(null)
    try {
      setDetail(await client.childReport(childId))
      setTab('reports')
    } catch {
      setError('Could not load that record.')
    }
  }

  /** Two clicks, because deleting recorded work is not undoable. */
  async function doReset() {
    if (!confirmingReset) {
      setConfirmingReset(true)
      setNotice(null)
      return
    }
    setBusy(true)
    setConfirmingReset(false)
    try {
      const result = await client.resetData(resetScope === 'all' ? null : resetScope)
      const name =
        resetScope === 'all'
          ? 'all children'
          : (rows.find((r) => r.child_id === resetScope)?.name ?? resetScope)
      setNotice(
        `Cleared ${name}: ${result.answers_deleted} answers, ` +
          `${result.rewards_deleted} point totals, ` +
          `${result.reward_events_deleted} reward records, ` +
          `${result.tests_deleted} tests.`,
      )
      setDetail(null)
      await refresh()
    } catch {
      setError('Could not clear the data.')
    } finally {
      setBusy(false)
    }
  }

  function childName(childId: string): string {
    return rows.find((r) => r.child_id === childId)?.name ?? childId
  }

  const classPercent =
    rows.length === 0
      ? 0
      : Math.round(rows.reduce((sum, r) => sum + r.percent, 0) / rows.length)

  const categories = [...new Set(bank.map((q) => q.category))]
  const activeSends =
    report?.totals.sent ?? tests.reduce(
      (sum, t) => sum + t.recipients.filter((r) => r.active).length,
      0,
    )

  return (
    <div className="screen">
      <div className="topbar">
        {/* "back one step": from a child's record this returns to the class
            list, because that is where the record was opened from */}
        <button
          onClick={() => {
            if (detail) {
              setDetail(null)
              setTab('children')
            } else {
              onExit()
            }
          }}
          aria-label={detail ? 'Back to the class list' : 'Leave the dashboard'}
        >
          {detail ? `\u2190 ${detail.name}` : '\u2190 Back'}
        </button>
        <h1 className="title">Teacher dashboard</h1>
        <button onClick={() => void refresh()} disabled={loading}>
          {loading ? 'Refreshing…' : '\u21bb Refresh'}
        </button>
      </div>

      {error && <div className="feedback wrong">{error}</div>}
      {notice && <div className="feedback">{notice}</div>}

      <div className="stat-strip">
        <Stat value={rows.length} label="Children" />
        <Stat value={`${classPercent}%`} label="Class completion" />
        <Stat value={tests.length} label="Tests made" />
        <Stat value={activeSends} label="Tests sent" />
        <Stat value={report?.totals.points_awarded ?? 0} label="Points" />
      </div>

      <div className="tab-bar" role="tablist">
        {(
          [
            ['children', 'Children'],
            ['tests', 'Tests'],
            ['rewards', 'Rewards'],
            ['reports', 'Reports'],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            role="tab"
            aria-selected={tab === id}
            className={'tab' + (tab === id ? ' tab--active' : '')}
            onClick={() => setTab(id)}
          >
            {label}
          </button>
        ))}
      </div>

      {/* ---------------- children ---------------- */}
      {tab === 'children' && (
        <div className="card">
          <h2 className="section-head">Children</h2>
          <table>
            <thead>
              <tr>
                <th>Child</th>
                <th>Points</th>
                <th style={{ width: '22%' }}>Completion</th>
                <th>Tests</th>
                <th>Chapters</th>
                <th>Record</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.child_id}>
                  <td style={{ fontWeight: 700 }}>
                    {(() => {
                      const src = avatarSrc(row.avatar)
                      return src ? (
                        <img
                          className="avatar-mini"
                          src={src}
                          alt=""
                          width={44}
                          height={44}
                        />
                      ) : null
                    })()}
                    {row.name}
                  </td>
                  <td className="mono">{row.points}</td>
                  <td>
                    <Bar
                      percent={row.percent}
                      label={`${row.solved_items}/${row.total_items} (${row.percent}%)`}
                    />
                  </td>
                  <td className="mono">
                    {row.test_count === 0
                      ? '\u2014'
                      : `${row.tests_complete}/${row.test_count}`}
                  </td>
                  <td className="mono" style={{ fontSize: 15 }}>
                    {row.per_chapter
                      .map((c) => `Ch${c.number} ${c.solved}/${c.total}`)
                      .join('  \u00b7  ')}
                  </td>
                  <td>
                    <button
                      style={{ minHeight: 48, minWidth: 84, fontSize: 15 }}
                      onClick={() => void openDetail(row.child_id)}
                    >
                      View
                    </button>
                  </td>
                </tr>
              ))}
              {rows.length === 0 && (
                <tr>
                  <td colSpan={6} className="muted">
                    No children found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* ---------------- tests ---------------- */}
      {tab === 'tests' && (
        <>
          <form className="card" onSubmit={sendTest}>
            <h2 className="section-head">Send a test</h2>
            <p className="muted" style={{ marginTop: 0 }}>
              Pick questions from the bank, then who should get them. A child
              only sees a test that was sent to them; everyone else sees just
              the curriculum.
            </p>

            <label className="field" style={{ maxWidth: 340 }}>
              <span>Test name</span>
              <input
                type="text"
                value={testTitle}
                onChange={(e) => setTestTitle(e.target.value)}
                placeholder="Test 1"
                maxLength={60}
              />
            </label>

            <h3 className="section-head section-head--muted" style={{ marginTop: 18 }}>
              Questions ({pickedQuestions.length} chosen of {bank.length})
            </h3>
            {categories.map((category) => (
              <div key={category} style={{ marginBottom: 10 }}>
                <div className="skill" style={{ marginBottom: 6 }}>
                  {category}
                </div>
                <div
                  style={{
                    display: 'grid',
                    gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))',
                    gap: 8,
                  }}
                >
                  {bank
                    .filter((q) => q.category === category)
                    .map((q) => {
                      const chosen = pickedQuestions.includes(q.question_id)
                      return (
                        <label
                          key={q.question_id}
                          style={{
                            display: 'flex',
                            alignItems: 'center',
                            gap: 10,
                            padding: '10px 12px',
                            borderRadius: 'var(--radius-sm)',
                            border: `1px solid ${chosen ? 'var(--primary)' : 'var(--border)'}`,
                            background: chosen ? 'var(--primary-soft)' : 'var(--surface)',
                            cursor: 'pointer',
                          }}
                        >
                          <input
                            type="checkbox"
                            checked={chosen}
                            onChange={() =>
                              setPickedQuestions((prev) =>
                                toggle(prev, q.question_id),
                              )
                            }
                          />
                          {/* the teacher sees exactly what the child will see */}
                          <span
                            style={{ display: 'grid', gap: 2, flex: 1 }}
                          >
                            <span>{q.prompt}</span>
                            <span style={{ fontSize: 20, lineHeight: 1.2 }}>
                              {q.visual ??
                                q.choices
                                  .map((c) => c.glyph ?? c.label)
                                  .join('  ')}
                            </span>
                          </span>
                        </label>
                      )
                    })}
                </div>
              </div>
            ))}

            <h3 className="section-head section-head--muted" style={{ marginTop: 18 }}>
              Send to ({pickedChildren.length} chosen)
            </h3>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              {rows.map((r) => {
                const chosen = pickedChildren.includes(r.child_id)
                return (
                  <button
                    key={r.child_id}
                    type="button"
                    className={chosen ? 'primary' : undefined}
                    style={{ minHeight: 56, minWidth: 110 }}
                    onClick={() =>
                      setPickedChildren((prev) => toggle(prev, r.child_id))
                    }
                    aria-pressed={chosen}
                  >
                    {r.name}
                  </button>
                )
              })}
            </div>

            <div style={{ marginTop: 'var(--s4)' }}>
              <button
                type="submit"
                className="primary"
                disabled={
                  busy ||
                  pickedQuestions.length === 0 ||
                  pickedChildren.length === 0
                }
              >
                Send test
              </button>
            </div>
          </form>

          <div className="card">
            <h2 className="section-head">Sent tests ({tests.length})</h2>
            {tests.length === 0 ? (
              <p className="muted">No tests sent yet. Children see only the curriculum.</p>
            ) : (
              <table>
                <thead>
                  <tr>
                    <th>Test</th>
                    <th>Questions</th>
                    <th>Held by</th>
                    <th>Sent</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {tests.map((test) => (
                    <tr key={test.test_id}>
                      <td style={{ fontWeight: 700 }}>{test.title}</td>
                      <td className="mono">{test.question_count}</td>
                      <td>
                        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                          {test.recipients
                            .filter((r) => r.active)
                            .map((r) => (
                              <button
                                key={r.child_id}
                                style={{ minHeight: 40, minWidth: 0, padding: '6px 12px', fontSize: 14 }}
                                title="Recall from this child"
                                onClick={() => void recall(test.test_id, r.child_id)}
                              >
                                {childName(r.child_id)} {'\u00d7'}
                              </button>
                            ))}
                          {test.recipients.every((r) => !r.active) && (
                            <span className="muted">nobody</span>
                          )}
                        </div>
                      </td>
                      <td className="mono" style={{ fontSize: 14 }}>
                        {test.created_at}
                      </td>
                      <td>
                        <button
                          style={{ minHeight: 48, minWidth: 84, fontSize: 15 }}
                          onClick={() => void removeTest(test.test_id)}
                        >
                          Delete
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </>
      )}

      {/* ---------------- rewards ---------------- */}
      {tab === 'rewards' && (
        <form className="card" onSubmit={submitReward} style={{ maxWidth: 560 }}>
          <h2 className="section-head">Give a reward</h2>
          <p className="muted" style={{ marginTop: 0 }}>
            Points are only ever added. A child cannot lose points here.
          </p>
          <div style={{ display: 'grid', gap: 'var(--s3)' }}>
            <label className="field">
              <span>Child</span>
              <select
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
            <label className="field">
              <span>Points to add</span>
              <input
                type="number"
                min={1}
                max={100}
                value={rewardPoints}
                onChange={(e) => setRewardPoints(e.target.value)}
              />
            </label>
            <label className="field">
              <span>Reason (required)</span>
              <input
                type="text"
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
      )}

      {/* ---------------- reports ---------------- */}
      {tab === 'reports' && (
        <>
          <div className="card">
            <h2 className="section-head">Recent rewards given</h2>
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
                      <td style={{ fontWeight: 600 }}>{childName(e.child_id)}</td>
                      <td className="mono" style={{ fontWeight: 700 }}>
                        +{e.points}
                      </td>
                      <td>{e.reason}</td>
                      <td className="muted">{e.awarded_by}</td>
                      <td className="mono" style={{ fontSize: 14 }}>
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

          {detail && (
            <div className="card">
              <h2 className="section-head">
                Record &mdash; {detail.name}
                <button
                  style={{ marginLeft: 'auto', minHeight: 48, minWidth: 84, fontSize: 15 }}
                  onClick={() => {
                    setDetail(null)
                    setTab('children')
                  }}
                >
                  Close
                </button>
              </h2>

              <p className="muted" style={{ marginTop: 0 }}>
                {detail.points} points &middot; {detail.solved_items} of{' '}
                {detail.total_items} questions answered correctly ({detail.percent}%)
              </p>

              <h3 className="section-head section-head--muted">By chapter</h3>
              {detail.per_chapter.map((chapter) => (
                <details key={chapter.chapter_id} open style={{ marginBottom: 10 }}>
                  <summary
                    style={{
                      cursor: 'pointer',
                      padding: '10px 0',
                      fontSize: 18,
                      fontWeight: 700,
                    }}
                  >
                    Chapter {chapter.number} &middot; {chapter.title} &mdash;{' '}
                    <span className="mono">
                      {chapter.solved}/{chapter.total} ({chapter.percent}%)
                    </span>
                  </summary>
                  <table>
                    <thead>
                      <tr>
                        <th>Activity</th>
                        <th>Answered correctly</th>
                        <th>Tries</th>
                        <th>Completion</th>
                      </tr>
                    </thead>
                    <tbody>
                      {chapter.lessons.map((lesson) => (
                        <tr key={lesson.lesson_id}>
                          <td style={{ fontWeight: 600 }}>{lesson.title}</td>
                          <td className="mono">
                            {lesson.solved}/{lesson.total}
                          </td>
                          <td className="mono">
                            {detail.per_lesson[lesson.lesson_id]?.attempted ?? 0}
                          </td>
                          <td>
                            <Bar percent={lesson.percent} label={`${lesson.percent}%`} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </details>
              ))}

              {detail.tests.length > 0 && (
                <>
                  <div className="divider" />
                  <h3 className="section-head section-head--muted">Tests sent</h3>
                  <table>
                    <thead>
                      <tr>
                        <th>Test</th>
                        <th>Answered</th>
                        <th>Completion</th>
                      </tr>
                    </thead>
                    <tbody>
                      {detail.tests.map((t) => (
                        <tr key={t.test_id}>
                          <td style={{ fontWeight: 600 }}>{t.title}</td>
                          <td className="mono">
                            {t.solved}/{t.total}
                          </td>
                          <td>
                            <Bar percent={t.percent} label={`${t.percent}%`} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </>
              )}

              <div className="divider" />
              <h3 className="section-head section-head--muted">
                Latest 10 questions answered
              </h3>
              {detail.recent_items.length > 0 ? (
                <table>
                  <thead>
                    <tr>
                      <th>Activity</th>
                      <th>Question</th>
                      <th>Tries</th>
                      <th>Result</th>
                      <th>Final answer</th>
                      <th>When</th>
                    </tr>
                  </thead>
                  <tbody>
                    {detail.recent_items.map((it) => (
                      <tr key={`${it.lesson_id}-${it.item_id}`}>
                        <td className="mono">
                          {it.lesson_id.startsWith('test-') ? 'test' : it.lesson_id}
                        </td>
                        <td>{it.prompt}</td>
                        <td className="mono">{it.attempts}</td>
                        <td>
                          <span
                            className="badge"
                            style={{
                              background: it.solved ? 'var(--success)' : 'var(--surface)',
                              color: it.solved ? 'var(--success-ink)' : 'var(--ink)',
                              borderColor: it.solved
                                ? 'transparent'
                                : 'var(--border-strong)',
                            }}
                          >
                            {it.solved ? 'correct' : 'not solved'}
                          </span>
                        </td>
                        <td className="mono">{it.final_answer ?? '\u2014'}</td>
                        <td className="mono" style={{ fontSize: 14 }}>
                          {it.updated_at}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <p className="muted">No answers recorded yet.</p>
              )}
            </div>
          )}

          <div className="card card--sunken">
            <h2 className="section-head section-head--muted">Clear recorded data</h2>
            <p className="muted" style={{ marginTop: 0 }}>
              Removes answers, points, reward records and sent tests. Children&apos;s
              accounts and passwords are kept. This cannot be undone.
            </p>
            <div
              style={{
                display: 'flex',
                gap: 'var(--s3)',
                alignItems: 'center',
                flexWrap: 'wrap',
              }}
            >
              <label className="field" style={{ minWidth: 260 }}>
                <span>Scope</span>
                <select
                  value={resetScope}
                  onChange={(e) => {
                    setResetScope(e.target.value)
                    setConfirmingReset(false)
                  }}
                >
                  <option value="all">All children</option>
                  {rows.map((r) => (
                    <option key={r.child_id} value={r.child_id}>
                      {r.name} only
                    </option>
                  ))}
                </select>
              </label>
              <button
                type="button"
                className={confirmingReset ? 'primary' : undefined}
                disabled={busy}
                onClick={() => void doReset()}
                style={{ minWidth: 240 }}
              >
                {confirmingReset ? 'Tap again to confirm' : 'Clear recorded data'}
              </button>
              {confirmingReset && (
                <button
                  type="button"
                  onClick={() => setConfirmingReset(false)}
                  style={{ minHeight: 48 }}
                >
                  Cancel
                </button>
              )}
            </div>
          </div>
        </>
      )}

      <p className="muted" style={{ marginTop: 'auto', fontSize: 16 }}>
        Completion counts questions answered correctly against the number of
        questions in each activity. The page refreshes every five seconds, so
        answers submitted on a tablet — including ones queued offline — appear
        here without a reload.
      </p>
    </div>
  )
}
