import { useEffect, useState } from 'react'
import type { ApiClient } from '../api/client'
import { audio } from '../audio/audioEngine'
import type { Assignment, Chapter } from '../api/types'

interface Props {
  client: ApiClient
  childName: string
  onOpenLesson: (lessonId: string) => void
  onOpenProgress: () => void
}

/**
 * What the child sees after signing in.
 *
 * The audience cannot read, so the screen leads with pictures: a chapter number
 * badge, a picture-free but big activity card, and status shown as a symbol
 * rather than a sentence. The words that remain are for the teacher or parent
 * standing next to the child, and every one of them is also in an aria-label.
 */
const STATUS_SYMBOL: Record<Assignment['status'], string> = {
  not_started: '\u25CB', // ○ nothing done yet
  in_progress: '\u25D0', // ◐ part way
  completed: '\u2713', // ✓ finished
}

export function ChildHomePage({
  client,
  childName,
  onOpenLesson,
  onOpenProgress,
}: Props) {
  const [chapters, setChapters] = useState<Chapter[]>([])
  const [tasks, setTasks] = useState<Assignment[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    client
      .listChapters()
      .then(setChapters)
      .catch(() => setError('Cannot load activities. Ask your teacher.'))
    // a teacher may have set new tasks since the last visit
    client
      .myAssignments()
      .then(setTasks)
      .catch(() => undefined)
  }, [client])

  const byLesson = new Map(tasks.map((t) => [t.lesson_id, t]))

  function open(lessonId: string) {
    void audio.unlock()
    audio.play('tap')
    onOpenLesson(lessonId)
  }

  return (
    <div className="screen">
      <div className="topbar">
        <h1 className="title">{childName}</h1>
        <button
          onClick={() => {
            void audio.unlock()
            audio.play('tap')
            onOpenProgress()
          }}
          aria-label="My progress"
        >
          <span aria-hidden="true">{'\u2B50'}</span> My progress
        </button>
      </div>

      {error && <div className="feedback wrong">{error}</div>}

      {tasks.length > 0 && (
        <div className="card">
          <h2 className="section-head" aria-label="Tasks from your teacher">
            <span aria-hidden="true">{'\u{1F4CB}'}</span> Tasks
          </h2>
          <div style={{ display: 'grid', gap: 'var(--s2)' }}>
            {tasks.map((task) => (
              <button
                key={task.assignment_id}
                onClick={() => open(task.lesson_id)}
                aria-label={`${task.lesson_title}, ${task.solved} of ${task.total} done`}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 'var(--s3)',
                  minHeight: 84,
                  textAlign: 'left',
                }}
              >
                <span
                  aria-hidden="true"
                  style={{
                    fontSize: 30,
                    lineHeight: 1,
                    color:
                      task.status === 'completed'
                        ? 'var(--success)'
                        : task.status === 'in_progress'
                          ? 'var(--primary)'
                          : 'var(--ink-muted)',
                  }}
                >
                  {STATUS_SYMBOL[task.status]}
                </span>
                <span style={{ display: 'grid', gap: 2 }}>
                  <strong style={{ fontSize: 22 }}>{task.lesson_title}</strong>
                  <span className="muted mono" style={{ fontSize: 16 }}>
                    {task.solved}/{task.total}
                  </span>
                </span>
                {task.note && (
                  <span className="muted" style={{ marginLeft: 'auto', fontSize: 16 }}>
                    {task.note}
                  </span>
                )}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* one block per curriculum chapter, in the order the teacher set out.
          A chapter with no questions yet (the teacher's own) is left out. */}
      {chapters
        .filter((chapter) => chapter.item_count > 0)
        .map((chapter) => (
        <section key={chapter.chapter_id} style={{ display: 'grid', gap: 'var(--s2)' }}>
          <div className="chapter-head">
            <span className="chapter-number" aria-hidden="true">
              {chapter.number}
            </span>
            <h2>{chapter.title}</h2>
            <span className="muted mono">{chapter.item_count}</span>
          </div>

          <div className="lesson-grid">
            {chapter.lessons.map((lesson) => {
              const task = byLesson.get(lesson.lesson_id)
              return (
                <button
                  key={lesson.lesson_id}
                  className="lesson-card"
                  onClick={() => open(lesson.lesson_id)}
                  aria-label={`${lesson.title}, ${lesson.item_count} questions${
                    task ? ', a task from your teacher' : ''
                  }`}
                >
                  {task && (
                    <span
                      aria-hidden="true"
                      style={{
                        fontSize: 22,
                        color:
                          task.status === 'completed'
                            ? 'var(--success)'
                            : 'var(--primary)',
                      }}
                    >
                      {STATUS_SYMBOL[task.status]}
                    </span>
                  )}
                  <span className="skill">{lesson.skill}</span>
                  <span className="name">{lesson.title}</span>
                  <span className="muted mono">{lesson.item_count}</span>
                </button>
              )
            })}
          </div>
        </section>
      ))}
    </div>
  )
}
