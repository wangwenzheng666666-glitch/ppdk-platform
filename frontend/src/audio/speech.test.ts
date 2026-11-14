/**
 * Speech engine tests.
 *
 * The browser's speech synthesis is stubbed, so the logic that matters is
 * verified without needing a device that has voices installed:
 *  - the right voice is chosen when several are offered
 *  - the question is spoken with a slowed-down rate and the right language
 *  - a mute, an empty string or a device with no voices refuses cleanly so the
 *    caller can fall back to a tone
 */

import { beforeEach, describe, expect, it, vi } from 'vitest'
import { SpeechEngine } from './speech'

interface FakeVoice {
  name: string
  lang: string
}

class FakeUtterance {
  text: string
  voice: FakeVoice | null = null
  lang = ''
  rate = 1
  pitch = 1
  volume = 1
  onstart: (() => void) | null = null
  constructor(text: string) {
    this.text = text
  }
}

function makeSynth(voices: FakeVoice[]) {
  const spoken: FakeUtterance[] = []
  const synth = {
    spoken,
    cancelled: 0,
    getVoices: () => voices,
    speak: (u: FakeUtterance) => {
      spoken.push(u)
      // real browsers fire this when audio actually starts
      queueMicrotask(() => u.onstart?.())
    },
    cancel: () => {
      synth.cancelled += 1
    },
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
  }
  return synth
}

function installSpeech(synth: ReturnType<typeof makeSynth> | null) {
  Object.defineProperty(window, 'speechSynthesis', {
    value: synth,
    configurable: true,
    writable: true,
  })
  vi.stubGlobal('SpeechSynthesisUtterance', FakeUtterance)
}

describe('SpeechEngine', () => {
  beforeEach(() => {
    vi.unstubAllGlobals()
  })

  it('prefers a natural English voice when several are offered', async () => {
    const synth = makeSynth([
      { name: 'Microsoft David', lang: 'en-US' },
      { name: 'Google UK English Female', lang: 'en-GB' },
      { name: 'Microsoft Zira', lang: 'en-US' },
      { name: 'Hortense', lang: 'fr-FR' },
    ])
    installSpeech(synth)
    const engine = new SpeechEngine()

    expect(await engine.prime()).toBe(true)
    expect(engine.voiceName).toBe('Google UK English Female')
  })

  it('falls back to any voice of the target language', async () => {
    const synth = makeSynth([
      { name: 'Hortense', lang: 'fr-FR' },
      { name: 'Some English Voice', lang: 'en-US' },
    ])
    installSpeech(synth)
    const engine = new SpeechEngine()

    expect(await engine.prime()).toBe(true)
    expect(engine.voiceName).toBe('Some English Voice')
  })

  it('speaks the question slowly and in the voice language', async () => {
    const synth = makeSynth([{ name: 'Google UK English Female', lang: 'en-GB' }])
    installSpeech(synth)
    const engine = new SpeechEngine()
    await engine.prime()

    expect(engine.speak('How many apples?')).toBe(true)

    const utterance = synth.spoken.at(-1)!
    expect(utterance.text).toBe('How many apples?')
    expect(utterance.lang).toBe('en-GB')
    // slowed for children, not the browser default of 1
    expect(utterance.rate).toBeLessThan(1)
    expect(utterance.rate).toBeGreaterThan(0.5)
  })

  it('cancels the previous question before starting a new one', async () => {
    const synth = makeSynth([{ name: 'A', lang: 'en-GB' }])
    installSpeech(synth)
    const engine = new SpeechEngine()
    await engine.prime()

    engine.speak('first')
    engine.speak('second')

    expect(synth.cancelled).toBeGreaterThanOrEqual(2)
    expect(synth.spoken.at(-1)!.text).toBe('second')
  })

  it('reports how long the device took to start speaking', async () => {
    const synth = makeSynth([{ name: 'A', lang: 'en-GB' }])
    installSpeech(synth)
    const engine = new SpeechEngine()
    await engine.prime()

    const latency = await new Promise<number>((resolve) => {
      engine.speak('hello', resolve)
    })
    expect(latency).toBeGreaterThanOrEqual(0)
    expect(latency).toBeLessThan(1000)
  })

  it('refuses to speak when muted', async () => {
    const synth = makeSynth([{ name: 'A', lang: 'en-GB' }])
    installSpeech(synth)
    const engine = new SpeechEngine()
    await engine.prime()

    engine.setMuted(true)
    expect(engine.speak('hello')).toBe(false)
    expect(synth.spoken).toHaveLength(0)
  })

  it('refuses to speak an empty prompt', async () => {
    const synth = makeSynth([{ name: 'A', lang: 'en-GB' }])
    installSpeech(synth)
    const engine = new SpeechEngine()
    await engine.prime()

    expect(engine.speak('   ')).toBe(false)
  })

  it('reports itself unavailable when the device has no speech support', async () => {
    installSpeech(null)
    const engine = new SpeechEngine()

    expect(engine.available).toBe(false)
    expect(await engine.prime()).toBe(false)
    // the caller falls back to a tone instead of failing the activity
    expect(engine.speak('hello')).toBe(false)
  })

  it('reports no voice when the device exposes none', async () => {
    const synth = makeSynth([])
    installSpeech(synth)
    const engine = new SpeechEngine()

    expect(await engine.prime()).toBe(false)
    expect(engine.hasVoice).toBe(false)
  })
})
