/**
 * The activity screen.
 *
 * Design constraints that come straight from the case study:
 *  - one question on screen, nothing else competing for attention
 *  - every answer button is at least 160px tall
 *  - the question is spoken, because these are listening tasks for children
 *    who cannot read it themselves
 *  - the reaction to a tap is drawn on the very next frame, before the server
 *    has replied; correctness arrives afterwards
 */

import { useCallback, useEffect, useRef, useState } from 'react'
import type { ApiClient } from '../api/client'
import type { Item } from '../api/types'
import { audio } from '../audio/audioEngine'
import { speech } from '../audio/speech'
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

/**
 * How many questions to fetch ahead.
 *
 * One is the minimum that keeps "Next" working, but it only survives a short
 * outage: the child finishes the question on screen and the next one, then has
 * nothing. Three ahead gives roughly four answerable questions with the network
 * down. The cost is a few extra small requests as the child advances, which is
 * the right trade for a classroom with unreliable Wi-Fi.
 */
const PREFETCH_AHEAD = 3

export function LessonRunnerPage({ client, lessonId, onExit, onPendingChange }: Props) {
  const [index, setIndex] = useState(0)
  const [item, setItem] = useState<Item | null>(null)
  const [feedback, setFeedback] = useState<Feedback | null>(null)
  const [selected, setSelected] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [done, setDone] = useState<boolean[]>([])
  const [retryUsed, setRetryUsed] = useState(false)
  // false only once the device has been asked and could not speak
  const [speechAvailable, setSpeechAvailable] = useState(true)
  const spokenFor = useRef<string | null>(null)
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
    spokenFor.current = null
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
        // fetch a few questions ahead, best effort: an outage should not stop
        // the child at the question they are already on
        for (let ahead = 1; ahead <= PREFETCH_AHEAD; ahead += 1) {
          const target = i + ahead
          if (target >= next.item_count || cache.current.has(target)) continue
          client
            .getItem(lessonId, target)
            .then((item) => cache.current.set(target, item))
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

  /**
   * Speak every new question on its own.
   *
   * `spokenFor` guards against re-speaking the same item on an unrelated
   * re-render. Failure is silent here: the text is always on screen, and
   * warning on every question would clutter devices with no voice installed.
   */
  useEffect(() => {
    if (!item) return
    if (spokenFor.current === item.item_id) return
    spokenFor.current = item.item_id
    void (async () => {
      const ok = await speech.prime()
      if (!mounted.current) return
      if (ok) speech.speak(item.prompt)
      else audio.play('tap')
    })()
  }, [item])

  // leaving the activity must not leave a voice talking to an empty room
  useEffect(() => () => speech.cancel(), [])

  /**
   * Replay the question on demand.
   *
   * If the device has no voice we must not fall back to telling the child to
   * "read it on screen" — reading is the one thing this audience cannot do.
   * The speaker button just shows a crossed speaker, which a teacher reads as
   * "no voice here" and a child reads as "this control is not working". The
   * child is never given an instruction they cannot follow.
   */
  function replayQuestion(): void {
    void audio.unlock()
    if (!item) return
    void (async () => {
      if (!speech.hasVoice) await speech.prime()
      const spoke = speech.speak(item.prompt)
      if (spoke) {
        setSpeechAvailable(true)
      } else {
        audio.play('tap')
        setSpeechAvailable(false)
      }
    })()
  }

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
    speech.cancel()
    if (item.index + 1 >= item.item_count) {
      onExit()
      return
    }
    setIndex(item.index + 1)
  }

  /**
   * Step back one question.
   *
   * Answers already submitted stay recorded on the server; if the child
   * re-answers, the newest answer replaces the earlier one, which is the same
   * rule that governs a retry.
   */
  function prev() {
    if (index === 0) return
    audio.play('tap')
    speech.cancel()
    setIndex(index - 1)
  }

  const locked =
    feedback !== null && (feedback.kind === 'correct' || feedback.kind === 'queued')

  return (
    <div className="screen">
      <div className="topbar">
        <div style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
          <button onClick={onExit} aria-label="Leave this activity">
            {'\u2190'} Back
          </button>
          <button
            onClick={prev}
            disabled={index === 0 || busy}
            aria-label="Previous question"
            title="Previous question"
          >
            {'\u25C0'}
          </button>
        </div>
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

      {!item && !error && <p className="muted">Loading{'\u2026'}</p>}

      {item && (
        <div className="stage">
          {/* the question first, then the picture it refers to */}
          <div className="prompt-row">
            <h2 className="prompt">{item.prompt}</h2>
            <button
              className={speechAvailable ? undefined : 'speaker-off'}
              aria-label={
                speechAvailable
                  ? 'Say the question again'
                  : 'This device has no speech voice'
              }
              onClick={() => replayQuestion()}
            >
              {speechAvailable ? '\u{1F50A}' : '\u{1F507}'}
            </button>
          </div>

          {item.visual && (
            <div className="prompt-visual" aria-hidden="true">
              {item.visual}
            </div>
          )}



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
                  aria-label={choice.label}
                  style={
                    isSelected && !showCorrect
                      ? { borderColor: 'var(--primary)', borderWidth: 6 }
                      : undefined
                  }
                >
                  {choice.glyph ? (
                    <>
                      <span className="choice-glyph" aria-hidden="true">
                        {choice.glyph}
                      </span>
                      <span className="choice-label">{choice.label}</span>
                    </>
                  ) : (
                    choice.label
                  )}
                </button>
              )
            })}
          </div>

          {(feedback || locked || retryUsed) && (
            <div className="action-row">
              {feedback && (
                <div
                  className={
                    'feedback' +
                    (feedback.kind === 'correct' || feedback.kind === 'queued'
                      ? ''
                      : ' wrong')
                  }
                  role="status"
                  aria-live="assertive"
                >
                  <span className="icon" aria-hidden="true">
                    {feedback.kind === 'correct'
                      ? '\u2713'
                      : feedback.kind === 'queued'
                        ? '\u2913'
                        : '\u21bb'}
                  </span>
                  <span>
                    {feedback.kind === 'correct' &&
                      `Well done! +${feedback.points} points`}
                    {feedback.kind === 'queued' &&
                      'Saved on this tablet \u2014 it will sync later'}
                    {feedback.kind === 'wrong' && feedback.hint}
                  </span>
                </div>
              )}

              {(locked || (feedback?.kind === 'wrong' && retryUsed)) && (
                <button className="primary" onClick={next}>
                  {item.index + 1 >= item.item_count ? 'Finish' : 'Next \u2192'}
                </button>
              )}
            </div>
          )}
        </div>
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
