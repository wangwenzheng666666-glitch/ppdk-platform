import { useEffect, useState } from 'react'
import type { ApiClient } from '../api/client'
import { audio } from '../audio/audioEngine'
import type { Assignment, LessonSummary } from '../api/types'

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
  const [lessons, setLessons] = useState<LessonSummary[]>([])
  const [tasks, setTasks] = useState<Assignment[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    client
      .listLessons()
      .then(setLessons)
      .catch(() => setError('Cannot load activities. Ask your teacher.'))
    // a teacher may have set new tasks since the last visit
    client
      .myAssignments()
      .then(setTasks)
      .catch(() => undefined)
  }, [client])

  const byLesson = new Map(tasks.map((t) => [t.lesson_id, t]))

  return (
    <div className="screen">
      <div className="topbar">
        <div>
          <h1 className="title">Hello, {childName}</h1>
          <p className="subtitle">
            {tasks.length > 0
              ? 'Your teacher set you some tasks'
              : 'Pick something to practise'}
          </p>
        </div>
      </div>

      {error && <div className="feedback wrong">{error}</div>}

      {tasks.length > 0 && (
        <div className="card" style={{ padding: 18 }}>
          <h2 style={{ margin: 0, fontSize: 20, letterSpacing: '0.04em' }}>
            YOUR TASKS
          </h2>
          <div style={{ display: 'grid', gap: 12, marginTop: 12 }}>
            {tasks.map((task) => (
              <div
                key={task.assignment_id}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 16,
                  flexWrap: 'wrap',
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
                      task.status === 'not_started' ? 'var(--ink)' : 'transparent',
                  }}
                >
                  {STATUS_LABEL[task.status]} {task.solved}/{task.total}
                </span>
                <strong style={{ fontSize: 20 }}>{task.lesson_title}</strong>
                {task.note && <span className="muted">{task.note}</span>}
                <button
                  style={{ minHeight: 64, marginLeft: 'auto' }}
                  onClick={() => {
                    void audio.unlock()
                    audio.play('tap')
                    onOpenLesson(task.lesson_id)
                  }}
                >
                  Start
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="lesson-grid">
        {lessons.map((lesson) => {
          const task = byLesson.get(lesson.lesson_id)
          return (
            <button
              key={lesson.lesson_id}
              className="lesson-card"
              onClick={() => {
                void audio.unlock()
                audio.play('tap')
                onOpenLesson(lesson.lesson_id)
              }}
              aria-label={`${lesson.title}, ${lesson.item_count} questions${
                task ? ', a task from your teacher' : ''
              }`}
              style={{ minHeight: 200, alignItems: 'center', textAlign: 'center' }}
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
    </div>
  )
}
