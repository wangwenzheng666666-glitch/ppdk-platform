import { useEffect, useState } from 'react'
import type { ApiClient } from '../api/client'
import { audio } from '../audio/audioEngine'
import type { Assignment, Chapter } from '../api/types'

interface Props {
  client: ApiClient
  childName: string
  onOpenLesson: (lessonId: string) => void
}

const STATUS_LABEL: Record<Assignment['status'], string> = {
  not_started: 'To do',
  in_progress: 'In progress',
  completed: 'Done',
}

export function ChildHomePage({ client, childName, onOpenLesson }: Props) {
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
  const totalQuestions = chapters.reduce((sum, c) => sum + c.item_count, 0)

  function open(lessonId: string) {
    void audio.unlock()
    audio.play('tap')
    onOpenLesson(lessonId)
  }

  return (
    <div className="screen">
      <div className="topbar">
        <div>
          <h1 className="title">Hello, {childName}</h1>
          <p className="subtitle">
            {tasks.length > 0
              ? 'Your teacher set you some tasks'
              : `${chapters.length} chapters · ${totalQuestions} questions`}
          </p>
        </div>
      </div>

      {error && <div className="feedback wrong">{error}</div>}

      {tasks.length > 0 && (
        <div className="card">
          <h2 className="section-head">Your tasks</h2>
          <div style={{ display: 'grid', gap: 'var(--s3)' }}>
            {tasks.map((task) => (
              <div
                key={task.assignment_id}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 'var(--s3)',
                  flexWrap: 'wrap',
                  padding: '10px 0',
                }}
              >
                <span
                  className="badge"
                  style={{
                    background:
                      task.status === 'completed'
                        ? 'var(--success)'
                        : task.status === 'in_progress'
                          ? 'var(--primary)'
                          : 'var(--surface)',
                    color:
                      task.status === 'completed'
                        ? 'var(--success-ink)'
                        : task.status === 'in_progress'
                          ? 'var(--primary-ink)'
                          : 'var(--ink)',
                    borderColor:
                      task.status === 'not_started' ? 'var(--border-strong)' : 'transparent',
                  }}
                >
                  {STATUS_LABEL[task.status]} {task.solved}/{task.total}
                </span>
                <strong style={{ fontSize: 22 }}>{task.lesson_title}</strong>
                {task.note && <span className="muted">{task.note}</span>}
                <button
                  style={{ minHeight: 64, minWidth: 96, marginLeft: 'auto' }}
                  onClick={() => open(task.lesson_id)}
                >
                  Start
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* one block per curriculum chapter, in the order the teacher set out */}
      {chapters.map((chapter) => (
        <section key={chapter.chapter_id} style={{ display: 'grid', gap: 'var(--s3)' }}>
          <div className="chapter-head">
            <span className="chapter-number">Chapter {chapter.number}</span>
            <h2>{chapter.title}</h2>
            <span className="muted">{chapter.item_count} questions</span>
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
                      className="badge"
                      style={{
                        background: 'var(--primary)',
                        color: 'var(--primary-ink)',
                        borderColor: 'transparent',
                        fontSize: 14,
                      }}
                    >
                      TASK · {STATUS_LABEL[task.status]}
                    </span>
                  )}
                  <span className="skill">{lesson.skill}</span>
                  <span className="name">{lesson.title}</span>
                  <span className="muted">{lesson.item_count} questions</span>
                </button>
              )
            })}
          </div>
        </section>
      ))}
    </div>
  )
}
