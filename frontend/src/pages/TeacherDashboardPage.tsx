import { useEffect, useState } from 'react'
import type { ApiClient } from '../api/client'
import type {
  ChildReport,
  ChildRow,
  LessonSummary,
  SummaryReport,
  TeacherQuestion,
} from '../api/types'
import { avatarSrc } from '../avatar'

interface Props {
  client: ApiClient
  onExit: () => void
}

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
  const [lessons, setLessons] = useState<LessonSummary[]>([])
  const [report, setReport] = useState<SummaryReport | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  // forms
  const [assignChild, setAssignChild] = useState('')
  const [assignChapter, setAssignChapter] = useState('')
  const [assignLesson, setAssignLesson] = useState('')
  const [assignNote, setAssignNote] = useState('')
  const [rewardChild, setRewardChild] = useState('')
  const [rewardPoints, setRewardPoints] = useState('5')
  const [rewardReason, setRewardReason] = useState('')
  const [busy, setBusy] = useState(false)
  // this was one long page; it is three focused views now
  const [tab, setTab] = useState<'children' | 'tasks' | 'questions' | 'reports'>(
    'children',
  )

  // "view answers" and "clear data"
  const [detail, setDetail] = useState<ChildReport | null>(null)
  const [resetScope, setResetScope] = useState('all')
  const [confirmingReset, setConfirmingReset] = useState(false)

  // the teacher's own questions, kept apart from the built-in bank
  const [questions, setQuestions] = useState<TeacherQuestion[]>([])
  const [qPrompt, setQPrompt] = useState('')
  const [qVisual, setQVisual] = useState('')
  const [qAnswer, setQAnswer] = useState('')
  const [qA, setQA] = useState('')
  const [qB, setQB] = useState('')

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
      // a failure here must not hide the class table, so it is separate
      client
        .listQuestions()
        .then(setQuestions)
        .catch(() => undefined)
      setError(null)
      setAssignChild((prev) => prev || children[0]?.child_id || '')
      setAssignLesson((prev) => prev || catalogue[0]?.lesson_id || '')
      setRewardChild((prev) => prev || children[0]?.child_id || '')
    } catch (err) {
      // one sentence used to cover three very different failures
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
      setNotice(`Assigned \u201c${created.lesson_title}\u201d to ${name}.`)
      setAssignNote('')
      await refresh()
    } catch {
      setError('Could not assign that task.')
    } finally {
      setBusy(false)
    }
  }

  async function submitReward(e: React.FormEvent) {    e.preventDefault()
    if (!rewardChild || !rewardReason.trim() || busy) return
    const points = Number(rewardPoints)
    if (!Number.isFinite(points) || points < 1) {
      setError('Enter a whole number of points between 1 and 100.')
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

  /** Open the per-question record for one child. */
  async function openDetail(childId: string) {
    setNotice(null)
    try {
      setDetail(await client.childReport(childId))
      setTab('reports')
    } catch {
      setError('Could not load that record.')
    }
  }

  async function submitQuestion(e: React.FormEvent) {
    e.preventDefault()
    if (busy) return
    const fields = [qAnswer.trim(), qA.trim(), qB.trim()]
    if (fields.some((f) => !f)) {
      setError('All three answers are needed.')
      return
    }
    setBusy(true)
    setError(null)
    setNotice(null)
    try {
      await client.createQuestion({
        prompt: qPrompt.trim(),
        answer: fields[0],
        distractor_a: fields[1],
        distractor_b: fields[2],
        visual: qVisual.trim() || undefined,
      })
      setNotice('Added. Children now see it under “From your teacher”.')
      setQPrompt('')
      setQVisual('')
      setQAnswer('')
      setQA('')
      setQB('')
      await refresh()
    } catch (err) {
      const status = (err as { status?: number }).status
      setError(
        status === 422
          ? 'The three answers must be different from each other.'
          : 'Could not add that question.',
      )
    } finally {
      setBusy(false)
    }
  }

  async function removeQuestion(questionId: string) {
    setError(null)
    try {
      await client.deleteQuestion(questionId)
      setNotice('Question removed.')
      await refresh()
    } catch {
      setError('Could not remove that question.')
    }
  }

  /** Two clicks, because deleting recorded work is not undoable. */
  async function doReset() {    if (!confirmingReset) {
      setConfirmingReset(true)
      setNotice(null)
      return
    }
    setBusy(true)
    setConfirmingReset(false)
    try {
      const result = await client.resetData(
        resetScope === 'all' ? null : resetScope,
      )
      const name =
        resetScope === 'all'
          ? 'all children'
          : (rows.find((r) => r.child_id === resetScope)?.name ?? resetScope)
      setNotice(
        `Cleared ${name}: ${result.answers_deleted} answers, ` +
          `${result.rewards_deleted} point totals, ` +
          `${result.reward_events_deleted} reward records, ` +
          `${result.assignments_deleted} tasks.`,
      )
      setDetail(null)
      await refresh()
    } catch {
      setError('Could not clear the data.')
    } finally {
      setBusy(false)
    }
  }

  const classPercent =
    rows.length === 0
      ? 0
      : Math.round(rows.reduce((sum, r) => sum + r.percent, 0) / rows.length)

  // the activity picker is a cascade: child -> chapter -> activity, the same
  // units the child's own screen is organised by
  const lessonGroups = (() => {
    const groups = new Map<
      string,
      { label: string; order: number; items: LessonSummary[] }
    >()
    for (const lesson of lessons) {
      const isOwn = lesson.chapter_id === 'ch-0'
      const group = groups.get(lesson.chapter_id) ?? {
        // the teacher's own chapter is not a numbered curriculum chapter
        label: isOwn
          ? lesson.chapter_title
          : `Chapter ${lesson.chapter_order} · ${lesson.chapter_title}`,
        order: lesson.chapter_order,
        items: [],
      }
      group.items.push(lesson)
      groups.set(lesson.chapter_id, group)
    }
    return [...groups.entries()]
      .map(([id, g]) => ({ chapterId: id, ...g }))
      .sort((a, b) => a.order - b.order)
  })()

  const currentGroup =
    lessonGroups.find((g) => g.chapterId === assignChapter) ?? lessonGroups[0]
  const activitiesInChapter = currentGroup?.items ?? []

  // a teacher reads "Count the apples", not "counting"
  const lessonTitle = new Map(lessons.map((l) => [l.lesson_id, l.title]))

  return (
    <div className="screen">
      <div className="topbar">
        <button onClick={onExit}>{'\u2190'} Back</button>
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
        <Stat value={report?.totals.assignments ?? 0} label="Tasks set" />
        <Stat value={report?.totals.completed_assignments ?? 0} label="Tasks done" />
        <Stat value={report?.totals.points_awarded ?? 0} label="Points" />
      </div>

      <div className="tab-bar" role="tablist">
        {(
          [
            ['children', 'Children'],
            ['tasks', 'Tasks & rewards'],
            ['questions', 'My questions'],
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

      {tab === 'children' && (
        <>
      {/* ---------------- children ---------------- */}
      <div className="card">
        <h2 className="section-head">Children</h2>
        <table>
          <thead>
            <tr>
              <th>Child</th>
              <th>Points</th>
              <th style={{ width: '22%' }}>Completion</th>
              <th>Tasks</th>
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
                      <img className="avatar-mini" src={src} alt="" width={44} height={44} />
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
                  {row.assigned_count === 0
                    ? '\u2014'
                    : `${row.assigned_completed}/${row.assigned_count}`}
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
        </>
      )}

      {tab === 'tasks' && (
        <>
      {/* ---------------- assign + reward ---------------- */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
          gap: 'var(--s4)',
        }}
      >
        <form className="card" onSubmit={submitAssign}>
          <h2 className="section-head">Set a task</h2>
          <div style={{ display: 'grid', gap: 'var(--s3)' }}>
            <label className="field">
              <span>Child</span>
              <select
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
            <label className="field">
              <span>Chapter</span>
              <select
                value={currentGroup?.chapterId ?? ''}
                onChange={(e) => {
                  setAssignChapter(e.target.value)
                  const first = lessonGroups.find(
                    (g) => g.chapterId === e.target.value,
                  )?.items[0]
                  if (first) setAssignLesson(first.lesson_id)
                }}
              >
                {lessonGroups.map((group) => (
                  <option key={group.chapterId} value={group.chapterId}>
                    {group.label} ({group.items.length} activities)
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>Activity</span>
              <select
                value={
                  activitiesInChapter.some((l) => l.lesson_id === assignLesson)
                    ? assignLesson
                    : (activitiesInChapter[0]?.lesson_id ?? '')
                }
                onChange={(e) => setAssignLesson(e.target.value)}
              >
                {activitiesInChapter.map((lesson) => (
                  <option key={lesson.lesson_id} value={lesson.lesson_id}>
                    {lesson.title} ({lesson.item_count} questions)
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>Note (optional)</span>
              <input
                type="text"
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
          <h2 className="section-head">Give a reward</h2>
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
      </div>
        </>
      )}

      {/* ---------------- the teacher's own questions ---------------- */}
      {tab === 'questions' && (
        <>
          <form className="card" onSubmit={submitQuestion}>
            <h2 className="section-head">Write a question</h2>
            <p className="muted" style={{ marginTop: 0 }}>
              These are yours. They appear in their own chapter, “From your
              teacher”, and never mix with the built-in activities.
            </p>
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
                gap: 'var(--s3)',
              }}
            >
              <label className="field" style={{ gridColumn: '1 / -1' }}>
                <span>Question</span>
                <input
                  type="text"
                  value={qPrompt}
                  onChange={(e) => setQPrompt(e.target.value)}
                  placeholder="What colour is the sky?"
                  required
                />
              </label>
              <label className="field">
                <span>Picture (optional emoji)</span>
                <input
                  type="text"
                  value={qVisual}
                  onChange={(e) => setQVisual(e.target.value)}
                  placeholder="☁️"
                  maxLength={4}
                />
              </label>
              <label className="field">
                <span>Correct answer</span>
                <input
                  type="text"
                  value={qAnswer}
                  onChange={(e) => setQAnswer(e.target.value)}
                  placeholder="Blue"
                  required
                />
              </label>
              <label className="field">
                <span>Wrong answer 1</span>
                <input
                  type="text"
                  value={qA}
                  onChange={(e) => setQA(e.target.value)}
                  placeholder="Red"
                  required
                />
              </label>
              <label className="field">
                <span>Wrong answer 2</span>
                <input
                  type="text"
                  value={qB}
                  onChange={(e) => setQB(e.target.value)}
                  placeholder="Green"
                  required
                />
              </label>
            </div>
            <div style={{ marginTop: 'var(--s3)' }}>
              <button
                type="submit"
                className="primary"
                disabled={busy || !qPrompt.trim()}
              >
                Add question
              </button>
            </div>
          </form>

          <div className="card">
            <h2 className="section-head">Your questions ({questions.length})</h2>
            {questions.length === 0 ? (
              <p className="muted">
                None yet. Children see nothing extra until you add one.
              </p>
            ) : (
              <table>
                <thead>
                  <tr>
                    <th>Question</th>
                    <th>Correct</th>
                    <th>The other two</th>
                    <th>Added</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {questions.map((q) => (
                    <tr key={q.question_id}>
                      <td>
                        {q.visual && (
                          <span aria-hidden="true" style={{ marginRight: 8 }}>
                            {q.visual}
                          </span>
                        )}
                        {q.prompt}
                      </td>
                      <td style={{ fontWeight: 700 }}>{q.answer}</td>
                      <td className="muted">
                        {q.choices.filter((c) => c !== q.answer).join(' · ')}
                      </td>
                      <td className="mono" style={{ fontSize: 14 }}>
                        {q.created_at}
                      </td>
                      <td>
                        <button
                          style={{ minHeight: 48, minWidth: 84, fontSize: 15 }}
                          onClick={() => void removeQuestion(q.question_id)}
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

      {tab === 'reports' && (
        <>
      {/* ---------------- reports ---------------- */}
      <div className="card">
        <h2 className="section-head">Reports</h2>

        <h3 className="section-head section-head--muted">Tasks</h3>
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
                  <td style={{ fontWeight: 600 }}>
                    {(() => {
                      const child = rows.find((r) => r.child_id === a.child_id)
                      const src = avatarSrc(child?.avatar)
                      return src ? (
                        <img className="avatar-mini" src={src} alt="" width={44} height={44} />
                      ) : null
                    })()}
                    {rows.find((r) => r.child_id === a.child_id)?.name ?? a.child_id}
                  </td>
                  <td>{a.lesson_title}</td>
                  <td className="mono">
                    {a.solved}/{a.total} ({a.percent}%)
                  </td>
                  <td>
                    <span className="badge">{a.status.replace('_', ' ')}</span>
                  </td>
                  <td className="muted">{a.note ?? '\u2014'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p className="muted">No tasks set yet.</p>
        )}

        <div className="divider" />

        <h3 className="section-head section-head--muted">Recent rewards given</h3>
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
                  <td style={{ fontWeight: 600 }}>
                    {rows.find((r) => r.child_id === e.child_id)?.name ?? e.child_id}
                  </td>
                  <td className="mono" style={{ fontWeight: 700 }}>
                    {e.points > 0 ? `+${e.points}` : e.points}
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
        </>
      )}

{/* ---------------- one child's answers ---------------- */}
      {tab === 'reports' && detail && (
        <div className="card">
          <h2 className="section-head">
            Record &mdash; {detail.name}
            <button
              style={{ marginLeft: 'auto', minHeight: 48, minWidth: 84, fontSize: 15 }}
              onClick={() => setDetail(null)}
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
                    <td>{lessonTitle.get(it.lesson_id) ?? it.lesson_id}</td>
                    <td>{it.prompt}</td>
                    <td className="mono">{it.attempts}</td>
                    <td>
                      <span
                        className="badge"
                        style={{
                          background: it.solved ? 'var(--success)' : 'var(--surface)',
                          color: it.solved ? 'var(--success-ink)' : 'var(--ink)',
                          borderColor: it.solved ? 'transparent' : 'var(--border-strong)',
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

          {detail.reward_history.length > 0 && (
            <>
              <div className="divider" />
              <h3 className="section-head section-head--muted">Rewards given</h3>
              <table>
                <thead>
                  <tr>
                    <th>Points</th>
                    <th>Reason</th>
                    <th>By</th>
                    <th>When</th>
                  </tr>
                </thead>
                <tbody>
                  {detail.reward_history.map((e, i) => (
                    <tr key={`${e.awarded_at}-${i}`}>
                      <td className="mono" style={{ fontWeight: 700 }}>
                        {e.points > 0 ? `+${e.points}` : e.points}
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
            </>
          )}
        </div>
      )}

      {tab === 'reports' && (
        <>
      {/* ---------------- clear data ---------------- */}
      <div className="card card--sunken">
        <h2 className="section-head section-head--muted">Clear recorded data</h2>
        <p className="muted" style={{ marginTop: 0 }}>
          Removes answers, points, reward records and tasks. Children&apos;s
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
