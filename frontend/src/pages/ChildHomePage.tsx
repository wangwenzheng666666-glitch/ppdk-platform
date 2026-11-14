import { useEffect, useState } from 'react'
import type { ApiClient } from '../api/client'
import { audio } from '../audio/audioEngine'
import type { LessonSummary } from '../api/types'

interface Props {
  client: ApiClient
  childName: string
  onOpenLesson: (lessonId: string) => void
}

export function ChildHomePage({ client, childName, onOpenLesson }: Props) {
  const [lessons, setLessons] = useState<LessonSummary[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    client
      .listLessons()
      .then(setLessons)
      .catch(() => setError('Cannot load activities. Ask your teacher.'))
  }, [client])

  return (
    <div className="screen">
      <div className="topbar">
        <div>
          <h1 className="title">Hello, {childName}</h1>
          <p className="subtitle">Pick something to practise</p>
        </div>
      </div>

      {error && <div className="feedback wrong">{error}</div>}

      <div className="lesson-grid">
        {lessons.map((lesson) => (
          <button
            key={lesson.lesson_id}
            className="lesson-card"
            onClick={() => {
              void audio.unlock()
              audio.play('tap')
              onOpenLesson(lesson.lesson_id)
            }}
            aria-label={`${lesson.title}, ${lesson.item_count} questions`}
          >
            <span className="skill">{lesson.skill}</span>
            <span className="name">{lesson.title}</span>
            <span className="muted">{lesson.item_count} questions</span>
          </button>
        ))}
      </div>
    </div>
  )
}
