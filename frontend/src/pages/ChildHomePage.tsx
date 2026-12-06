import { useEffect, useState } from 'react'
import type { ApiClient } from '../api/client'
import { audio } from '../audio/audioEngine'
import { Stars } from '../components/Stars'
import type { Chapter } from '../api/types'

interface Props {
  client: ApiClient
  childName: string
  onOpenLesson: (lessonId: string) => void
  onOpenProgress: () => void
}

/**
 * What the child sees after signing in.
 *
 * Two kinds of chapter, in this order: the built-in curriculum, which everybody
 * has, and then "From your teacher", which only exists if a test was sent to
 * this child. Nothing here tells a child to read — the audience cannot.
 */
export function ChildHomePage({
  client,
  childName,
  onOpenLesson,
  onOpenProgress,
}: Props) {
  const [chapters, setChapters] = useState<Chapter[]>([])
  const [points, setPoints] = useState(0)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    client
      .listChapters()
      .then(setChapters)
      .catch(() => setError('Cannot load activities. Ask your teacher.'))
    // the star row is the reward made visible; it is re-read every time the
    // child comes back from an activity
    client
      .myProgress()
      .then((data) => setPoints(data.points))
      .catch(() => undefined)
  }, [client])

  function open(lessonId: string) {
    void audio.unlock()
    audio.play('tap')
    onOpenLesson(lessonId)
  }

  const curriculum = chapters.filter((c) => c.chapter_id !== 'ch-teacher')
  const fromTeacher = chapters.filter((c) => c.chapter_id === 'ch-teacher')

  return (
    <div className="screen">
      <div className="topbar">
        <div>
          <h1 className="title">{childName}</h1>
          <Stars points={points} />
        </div>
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

      {/* the curriculum: the same for every child */}
      {curriculum.map((chapter) => (
        <section key={chapter.chapter_id} style={{ display: 'grid', gap: 'var(--s2)' }}>
          <div className="chapter-head">
            <span className="chapter-number" aria-hidden="true">
              {chapter.number}
            </span>
            <h2>{chapter.title}</h2>
            <span className="muted mono">{chapter.item_count}</span>
          </div>

          <div className="lesson-grid">
            {chapter.lessons.map((lesson) => (
              <button
                key={lesson.lesson_id}
                className="lesson-card"
                onClick={() => open(lesson.lesson_id)}
                aria-label={`${lesson.title}, ${lesson.item_count} questions`}
              >
                <span className="skill">{lesson.skill}</span>
                <span className="name">{lesson.title}</span>
                <span className="muted mono">{lesson.item_count}</span>
              </button>
            ))}
          </div>
        </section>
      ))}

      {/* tests a teacher sent to this child; absent for everyone else */}
      {fromTeacher.map((chapter) => (
        <section
          key={chapter.chapter_id}
          style={{ display: 'grid', gap: 'var(--s2)' }}
        >
          <div className="chapter-head">
            <span className="chapter-number" aria-hidden="true">
              {'\u{1F4CB}'}
            </span>
            <h2>{chapter.title}</h2>
            <span className="muted mono">{chapter.item_count}</span>
          </div>

          <div className="lesson-grid">
            {chapter.lessons.map((lesson) => (
              <button
                key={lesson.lesson_id}
                className="lesson-card lesson-card--test"
                onClick={() => open(lesson.lesson_id)}
                aria-label={`${lesson.title}, test, ${lesson.item_count} questions`}
              >
                <span className="skill">test</span>
                <span className="name">{lesson.title}</span>
                <span className="muted mono">{lesson.item_count}</span>
              </button>
            ))}
          </div>
        </section>
      ))}
    </div>
  )
}
