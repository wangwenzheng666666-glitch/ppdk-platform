import { useEffect, useState } from 'react'
import type { ApiClient } from '../api/client'
import type { MyProgress } from '../api/types'
import { audio } from '../audio/audioEngine'

interface Props {
  client: ApiClient
  childName: string
  onBack: () => void
}

/**
 * "My progress" for the child.
 *
 * Assignment 1 promises that children review their progress, so this is theirs,
 * not the teacher's: three chapter rings, a star count, and one row per
 * activity. The numbers are there for a grown-up standing next to them; the
 * child reads the amount of colour in each ring.
 */
export function ChildProgressPage({ client, childName, onBack }: Props) {
  const [data, setData] = useState<MyProgress | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    client
      .myProgress()
      .then(setData)
      .catch(() => setError('Cannot load your progress right now.'))
  }, [client])

  return (
    <div className="screen">
      <div className="topbar">
        <button
          onClick={() => {
            void audio.unlock()
            audio.play('tap')
            onBack()
          }}
          aria-label="Go back"
        >
          {'\u2190'} Back
        </button>
        <h1 className="title">My progress</h1>
        <span className="badge" aria-label={`${data?.points ?? 0} points`}>
          <span aria-hidden="true">{'\u2B50'}</span>
          <span className="mono">{data?.points ?? 0}</span>
        </span>
      </div>

      {error && <div className="feedback wrong">{error}</div>}

      {!data && !error && <p className="muted">Loading{'\u2026'}</p>}

      {data && (
        <>
          <p className="subtitle" style={{ marginTop: 0 }}>
            {childName} &middot; {data.solved_items} of {data.total_items}{' '}
            questions done
          </p>

          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))',
              gap: 'var(--s4)',
            }}
          >
            {data.chapters.map((chapter) => {
              const pct = Math.max(0, Math.min(100, chapter.percent))
              const complete = chapter.total > 0 && chapter.solved >= chapter.total
              return (
                <div
                  key={chapter.chapter_id}
                  className="card"
                  style={{ display: 'grid', justifyItems: 'center', gap: 8 }}
                >
                  {/* a ring reads as "how full" without needing the number */}
                  <div
                    style={{
                      width: 132,
                      height: 132,
                      borderRadius: '50%',
                      background: `conic-gradient(
                        ${complete ? 'var(--success)' : 'var(--primary)'} ${pct * 3.6}deg,
                        var(--surface-sunken) 0deg
                      )`,
                      display: 'grid',
                      placeItems: 'center',
                      boxShadow: 'inset 0 0 0 1px var(--border)',
                    }}
                    role="img"
                    aria-label={`Chapter ${chapter.number}: ${chapter.solved} of ${chapter.total} done`}
                  >
                    <div
                      style={{
                        width: 96,
                        height: 96,
                        borderRadius: '50%',
                        background: 'var(--surface)',
                        display: 'grid',
                        placeItems: 'center',
                        fontSize: 30,
                        fontWeight: 800,
                      }}
                    >
                      {complete ? '\u2713' : `${pct}%`}
                    </div>
                  </div>

                  <strong style={{ fontSize: 20 }}>{chapter.title}</strong>
                  <span className="muted mono">
                    {chapter.solved}/{chapter.total}
                  </span>
                </div>
              )
            })}
          </div>

          <div className="card">
            <h2 className="section-head">What I have done</h2>
            <table>
              <thead>
                <tr>
                  <th>Chapter</th>
                  <th>Activity</th>
                  <th>Done</th>
                  <th>Progress</th>
                </tr>
              </thead>
              <tbody>
                {data.chapters.flatMap((chapter) =>
                  chapter.lessons.map((lesson) => {
                    const done =
                      lesson.total > 0 && lesson.solved >= lesson.total
                    return (
                      <tr key={lesson.lesson_id}>
                        <td className="mono">Ch {chapter.number}</td>
                        <td style={{ fontWeight: 600 }}>{lesson.title}</td>
                        <td className="mono">
                          {lesson.solved}/{lesson.total}
                        </td>
                        <td>
                          <div
                            style={{
                              height: 10,
                              borderRadius: 999,
                              background: 'var(--surface-sunken)',
                              overflow: 'hidden',
                              minWidth: 120,
                            }}
                          >
                            <div
                              style={{
                                width: `${lesson.percent}%`,
                                height: '100%',
                                borderRadius: 999,
                                background: done
                                  ? 'var(--success)'
                                  : 'var(--primary)',
                              }}
                            />
                          </div>
                        </td>
                      </tr>
                    )
                  }),
                )}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  )
}
