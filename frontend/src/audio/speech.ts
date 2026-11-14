/**
 * Spoken prompts via the Web Speech API.
 *
 * The activities are listening tasks for children who cannot read, so the
 * question has to be spoken, not just shown. `speechSynthesis` is built into
 * every current browser and uses the operating system voices, so there is
 * nothing to download and nothing to ship.
 *
 * If a device has no voices available (some locked-down tablets), `speak()`
 * returns false and the caller falls back to a non-verbal cue — the activity
 * must never become unusable because audio is missing.
 */

type VoicePreference = { lang: string; hints: string[] }

// Most natural-sounding first. These are the voices actually shipped with
// Windows, macOS and Android; anything else still works, it is just ranked lower.
const PREFERRED: VoicePreference[] = [
  { lang: 'en-GB', hints: ['natural', 'google uk english female', 'libby', 'sonia', 'hazel', 'zira'] },
  { lang: 'en-US', hints: ['natural', 'google us english', 'aria', 'jenny', 'samantha', 'zira'] },
  { lang: 'en', hints: [] },
]

export class SpeechEngine {
  private synth: SpeechSynthesis | null = null
  private voice: SpeechSynthesisVoice | null = null
  private primed = false
  private muted = false
  /** Slower than conversational speech; our learners need the extra time. */
  rate = 0.85
  pitch = 1.05

  private ensure(): SpeechSynthesis | null {
    if (this.synth) return this.synth
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) return null
    this.synth = window.speechSynthesis
    return this.synth
  }

  get available(): boolean {
    return this.ensure() !== null
  }

  get voiceName(): string | null {
    return this.voice?.name ?? null
  }

  get hasVoice(): boolean {
    return this.voice !== null
  }

  /**
   * Voices load asynchronously in Chrome; wait for them once and pick the best
   * English voice available.
   */
  async prime(): Promise<boolean> {
    const synth = this.ensure()
    if (!synth) return false
    if (this.primed) return this.voice !== null

    const pick = () => {
      const voices = synth.getVoices()
      if (voices.length === 0) return null
      for (const pref of PREFERRED) {
        const inLang = voices.filter((v) => v.lang?.toLowerCase().startsWith(pref.lang.toLowerCase()))
        if (inLang.length === 0) continue
        for (const hint of pref.hints) {
          const hit = inLang.find((v) => v.name.toLowerCase().includes(hint))
          if (hit) return hit
        }
        return inLang[0]
      }
      return voices[0] ?? null
    }

    this.voice = pick()
    if (!this.voice) {
      // wait for the voiceschanged event, but never longer than a second
      await new Promise<void>((resolve) => {
        let done = false
        const finish = () => {
          if (done) return
          done = true
          synth.removeEventListener('voiceschanged', finish)
          resolve()
        }
        synth.addEventListener('voiceschanged', finish)
        setTimeout(finish, 1000)
      })
      this.voice = pick()
    }

    this.primed = true
    return this.voice !== null
  }

  setMuted(value: boolean): void {
    this.muted = value
    if (value) this.cancel()
  }

  get isMuted(): boolean {
    return this.muted
  }

  cancel(): void {
    this.ensure()?.cancel()
  }

  /**
   * Speak `text`. Returns false when speech is unavailable, so the caller can
   * fall back to a tone.
   *
   * `onStart` receives the delay in milliseconds between the call and the
   * moment the device actually began speaking — the number that matters for
   * the audio side of the feedback budget.
   */
  speak(text: string, onStart?: (ms: number) => void): boolean {
    const synth = this.ensure()
    if (!synth || this.muted || !text.trim()) return false

    // a new question should not queue behind the previous one
    synth.cancel()

    const utterance = new SpeechSynthesisUtterance(text)
    if (this.voice) utterance.voice = this.voice
    utterance.lang = this.voice?.lang ?? 'en-GB'
    utterance.rate = this.rate
    utterance.pitch = this.pitch
    utterance.volume = 1

    const calledAt = performance.now()
    if (onStart) {
      let reported = false
      utterance.onstart = () => {
        if (reported) return
        reported = true
        onStart(performance.now() - calledAt)
      }
    }

    synth.speak(utterance)
    return true
  }
}

export const speech = new SpeechEngine()
