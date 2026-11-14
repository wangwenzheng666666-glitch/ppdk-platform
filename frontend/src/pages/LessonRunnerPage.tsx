/**
 * The activity screen.
 *
 * Design constraints that come straight from the case study:
 *  - one question on screen, nothing else competing for attention
 *  - every answer button is at least 160px tall
 *  - the reaction to a tap is drawn on the very next frame, before the server
 *    has replied; correctness arrives afterwards
 */

import { useCallback, useEffect, useRef, useState } from 'react'
import type { ApiClient } from '../api/client'
import type { Item } from '../api/types'
import { audio } from '../audio/audioEngine'
import { measureAck, recordRoundTrip } from '../state/perfLog'

type Feedback =
  | { kind: 'correct'; points: number; hint: null }
  | { kind: 'wrong'; points: 0; hint: string }
  | { kind: 'queued'; points: 0; hint: null }

interface Props {
  client: ApiClient
  lessonId: string
  onExit: () => void
  onPendingChange: () => void
}

export function LessonRunnerPage({ client, lessonId, onExit, onPendingChange }: Props) {
  const [index, setIndex] = useState(0)
  const [item, setItem] = useState<Item | null>(null)
  const [feedback, setFeedback] = useState<Feedback | null>(null)
  const [selected, setSelected] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [done, setDone] = useState<boolean[]>([])
  const [retryUsed, setRetryUsed] = useState(false)
  const mounted = useRef(true)

  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
    }
  }, [])

  /**
   * Items are cached as they arrive and the next one is prefetched, so a
   * connection that drops mid-activity does not strand the child on a question
   * they cannot advance past. This is part of the offline-resilience attribute.
   */
  const cache = useRef<Map<number, Item>>(new Map())

  // a different activity must not reuse another lesson's cached questions
  useEffect(() => {
    cache.current.clear()
  }, [lessonId])

  const load = useCallback(
    async (i: number) => {
      setError(null)
      setFeedback(null)
      setSelected(null)
      setRetryUsed(false)

      const cached = cache.current.get(i)
      if (cached) {
        if (mounted.current) setItem(cached)
      }

      try {
        const next = await client.getItem(lessonId, i)
        cache.current.set(i, next)
        if (mounted.current) setItem(next)
        // best-effort prefetch of the following question
        if (i + 1 < next.item_count && !cache.current.has(i + 1)) {
          client
            .getItem(lessonId, i + 1)
            .then((ahead) => cache.current.set(i + 1, ahead))
            .catch(() => undefined)
        }
      } catch {
        if (!cached && mounted.current) {
          setError('This question is not available offline yet.')
        }
      }
    },
    [client, lessonId],
  )

  useEffect(() => {
    void load(index)
  }, [index, load])

  function choose(value: string) {
    if (busy || !item) return

    // --- immediate acknowledgement: this is the <100 ms requirement ---
    const t0 = performance.now()
    setSelected(value)
    setBusy(true)
    const audioMs = audio.play('tap')
    measureAck(t0, audioMs)

    const requestT0 = performance.now()
    void (async () => {
      try {
        const result = await client.submitAttempt(lessonId, item.item_id, value)
        recordRoundTrip(performance.now() - requestT0)
        if (!mounted.current) return

        if (result.online) {
          const outcome = result.outcome
          if (outcome.correct) {
            audio.play('success')
            setFeedback({ kind: 'correct', points: outcome.points_awarded, hint: null })
            setDone((d) => toggle(d, item.index))
          } else {
            audio.play('hint')
            setFeedback({
              kind: 'wrong',
              points: 0,
              hint: outcome.hint ?? 'Try once more.',
            })
            setRetryUsed(outcome.retries_left === 0)
          }
        } else {
          // offline: the answer is safe on the tablet
          audio.play('success')
          setFeedback({ kind: 'queued', points: 0, hint: null })
          setDone((d) => toggle(d, item.index))
          onPendingChange()
        }
      } catch (err) {
        if (!mounted.current) return
        setError(readableError(err))
        setSelected(null)
      } finally {
        if (mounted.current) setBusy(false)
      }
    })()
  }

  function next() {
    if (!item) return
    audio.play('tap')
    if (item.index + 1 >= item.item_count) {
      onExit()
      return
    }
    setIndex(item.index + 1)
  }

  const locked = feedback !== null && (feedback.kind === 'correct' || feedback.kind === 'queued')

  return (
    <div className="screen">
      <div className="topbar">
        <button onClick={onExit} aria-label="Leave this activity">
          ← Back
        </button>
        <div className="progress-dots" aria-label="Progress">
          {Array.from({ length: item?.item_count ?? 0 }).map((_, i) => (
            <span
              key={i}
              className={
                'dot' + (done[i] ? ' done' : '') + (i === item?.index ? ' current' : '')
              }
            />
          ))}
        </div>
        <span className="muted">
          {item ? `${item.index + 1} / ${item.item_count}` : ''}
        </span>
      </div>

      {error && <div className="feedback wrong">{error}</div>}

      {!item && !error && <p className="muted">Loading…</p>}

      {item && (
        <>
          <div className="prompt-row">
            <h2 className="prompt">{item.prompt}</h2>
            <button
              aria-label="Read the question again"
              onClick={() => {
                void audio.unlock()
                audio.play('tap')
              }}
            >
              🔊
            </button>
          </div>

          <div className="choice-grid">
            {item.choices.map((choice) => {
              const isSelected = selected === choice.value
              const showCorrect = locked && isSelected
              return (
                <button
                  key={choice.value}
                  className={'choice' + (showCorrect ? ' primary' : '')}
                  onClick={() => choose(choice.value)}
                  disabled={busy || locked}
                  aria-pressed={isSelected}
                  style={
                    isSelected && !showCorrect
                      ? { borderColor: 'var(--primary)', borderWidth: 6 }
                      : undefined
                  }
                >
                  {choice.label}
                </button>
              )
            })}
          </div>

          {feedback && (
            <div
              className={'feedback' + (feedback.kind === 'correct' || feedback.kind === 'queued' ? '' : ' wrong')}
              role="status"
              aria-live="assertive"
            >
              <span className="icon" aria-hidden="true">
                {feedback.kind === 'correct' ? '✓' : feedback.kind === 'queued' ? '⤓' : '↻'}
              </span>
              <span>
                {feedback.kind === 'correct' && `Well done! +${feedback.points} points`}
                {feedback.kind === 'queued' && 'Saved on this tablet — it will sync later'}
                {feedback.kind === 'wrong' && feedback.hint}
                {feedback.kind === 'wrong' && retryUsed
                  ? ' '
                  : null}
              </span>
            </div>
          )}

          {(locked || (feedback?.kind === 'wrong' && retryUsed)) && (
            <button className="primary" onClick={next} style={{ minHeight: 96 }}>
              {item.index + 1 >= item.item_count ? 'Finish' : 'Next →'}
            </button>
          )}
        </>
      )}
    </div>
  )
}

function toggle(list: boolean[], index: number): boolean[] {
  const copy = [...list]
  copy[index] = true
  return copy
}

function readableError(err: unknown): string {
  const status = (err as { status?: number }).status
  if (status === 409) return 'No tries left for this question. Move on.'
  if (status === 403) return 'This account cannot answer questions.'
  return 'Something went wrong. Your answer was not lost.'
}
