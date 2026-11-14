/**
 * Audio feedback with no network and no decode on the hot path.
 *
 * Assignment 2 requires visual and sound feedback in under 100 ms.  Loading an
 * mp3 per interaction cannot meet that: the fetch + decode alone costs far more
 * than the budget.  Instead every cue is synthesised from an oscillator on an
 * audio graph that is created once, on the first tap, and then reused.
 *
 * `measureScheduleLatency()` reports the time between the call and the moment
 * the note is scheduled on the audio clock, which is the part the app controls.
 */

type Cue = 'success' | 'hint' | 'tap'

interface Note {
  freq: number
  at: number
  duration: number
}

const CUES: Record<Cue, Note[]> = {
  // rising two-note chime: "you did it"
  success: [
    { freq: 784, at: 0, duration: 0.12 },
    { freq: 1046, at: 0.11, duration: 0.18 },
  ],
  // gentle falling single tone: "try again", deliberately not harsh
  hint: [{ freq: 330, at: 0, duration: 0.2 }],
  // very short click for touch confirmation
  tap: [{ freq: 880, at: 0, duration: 0.03 }],
}

export class AudioEngine {
  private ctx: AudioContext | null = null
  private master: GainNode | null = null
  private muted = false

  get ready(): boolean {
    return this.ctx !== null && this.ctx.state === 'running'
  }

  /** Must be called from a user gesture (a tap) to satisfy autoplay policies. */
  async unlock(): Promise<boolean> {
    if (this.ctx) {
      if (this.ctx.state === 'suspended') await this.resumeWithTimeout()
      return this.ready
    }
    const Ctor: typeof AudioContext | undefined =
      window.AudioContext ??
      (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext
    if (!Ctor) return false
    try {
      this.ctx = new Ctor()
      this.master = this.ctx.createGain()
      this.master.gain.value = 0.18
      this.master.connect(this.ctx.destination)
      if (this.ctx.state === 'suspended') await this.resumeWithTimeout()
      return this.ready
    } catch {
      this.ctx = null
      this.master = null
      return false
    }
  }

  /**
   * `resume()` never settles when the browser refuses to start audio (no
   * trusted gesture, locked-down device, headless automation).  Audio is a
   * nice-to-have: the UI must never be left waiting for it.
   */
  private async resumeWithTimeout(): Promise<void> {
    if (!this.ctx) return
    await Promise.race([
      this.ctx.resume().catch(() => undefined),
      new Promise<void>((resolve) => setTimeout(resolve, 250)),
    ])
  }

  setMuted(value: boolean): void {
    this.muted = value
    if (this.master) this.master.gain.value = value ? 0 : 0.18
  }

  get isMuted(): boolean {
    return this.muted
  }

  /**
   * Play a cue.  Returns the scheduling latency in milliseconds, or null when
   * audio is unavailable (the caller still shows the visual feedback).
   */
  play(cue: Cue): number | null {
    if (!this.ctx || !this.master || this.muted) return null
    const ctx = this.ctx
    const t0 = performance.now()
    const start = ctx.currentTime
    for (const note of CUES[cue]) {
      const osc = ctx.createOscillator()
      const gain = ctx.createGain()
      osc.type = 'sine'
      osc.frequency.value = note.freq
      const at = start + note.at
      // short attack/release so nothing clicks
      gain.gain.setValueAtTime(0.0001, at)
      gain.gain.exponentialRampToValueAtTime(1, at + 0.01)
      gain.gain.exponentialRampToValueAtTime(0.0001, at + note.duration)
      osc.connect(gain)
      gain.connect(this.master)
      osc.start(at)
      osc.stop(at + note.duration + 0.02)
    }
    return performance.now() - t0
  }
}

export const audio = new AudioEngine()
