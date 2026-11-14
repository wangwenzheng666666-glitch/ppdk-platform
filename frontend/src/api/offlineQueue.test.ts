/**
 * Offline resilience evidence.
 *
 * These tests drive the queue the same way the tablet does: answers go in while
 * offline, and must come out in order, exactly once, when the network returns.
 */

import { beforeEach, describe, expect, it, vi } from 'vitest'
import { OfflineQueue } from './offlineQueue'

describe('OfflineQueue', () => {
  let queue: OfflineQueue

  beforeEach(() => {
    localStorage.clear()
    queue = new OfflineQueue(localStorage, 'test.queue')
  })

  it('stores answers while offline', () => {
    queue.enqueue('counting', 'c-1', '2')
    queue.enqueue('counting', 'c-2', '3')
    expect(queue.size()).toBe(2)
    expect(queue.list().map((a) => a.item_id)).toEqual(['c-1', 'c-2'])
  })

  it('replays every answer in order and empties the queue', async () => {
    queue.enqueue('counting', 'c-1', '2')
    queue.enqueue('counting', 'c-2', '3')
    queue.enqueue('literacy', 'l-1', 'B')

    const seen: string[] = []
    const report = await queue.flush(async (attempt) => {
      seen.push(`${attempt.lesson_id}/${attempt.item_id}=${attempt.answer}`)
    })

    expect(seen).toEqual([
      'counting/c-1=2',
      'counting/c-2=3',
      'literacy/l-1=B',
    ])
    expect(report).toEqual({ flushed: 3, remaining: 0, failed: false })
    expect(queue.size()).toBe(0)
  })

  it('keeps the unsent answers when the connection drops mid-flush', async () => {
    queue.enqueue('counting', 'c-1', '2')
    queue.enqueue('counting', 'c-2', '3')
    queue.enqueue('counting', 'c-3', '1')

    let calls = 0
    const report = await queue.flush(async () => {
      calls += 1
      if (calls === 2) throw new Error('network down')
    })

    expect(report.flushed).toBe(1)
    expect(report.failed).toBe(true)
    // the failed attempt and everything after it must still be there
    expect(report.remaining).toBe(2)
    expect(queue.list().map((a) => a.item_id)).toEqual(['c-2', 'c-3'])
  })

  it('resumes from the failed attempt on the next flush', async () => {
    queue.enqueue('counting', 'c-1', '2')
    queue.enqueue('counting', 'c-2', '3')

    let fail = true
    await queue.flush(async (a) => {
      if (fail && a.item_id === 'c-2') throw new Error('offline')
    })
    expect(queue.size()).toBe(1)

    fail = false
    const second = await queue.flush(async () => {})
    expect(second.flushed).toBe(1)
    expect(queue.size()).toBe(0)
  })

  it('survives a corrupted storage entry instead of crashing the app', () => {
    localStorage.setItem('test.queue', '{not valid json')
    expect(queue.size()).toBe(0)
    queue.enqueue('counting', 'c-1', '2')
    expect(queue.size()).toBe(1)
  })

  it('degrades to memory when localStorage is unavailable (private mode)', async () => {
    const hostile: Storage = {
      getItem: () => {
        throw new Error('denied')
      },
      setItem: () => {
        throw new Error('denied')
      },
      removeItem: () => {
        throw new Error('denied')
      },
      clear: vi.fn(),
      key: () => null,
      length: 0,
    }
    const q = new OfflineQueue(hostile, 'x')

    // must not throw: the interaction is far more important than persisting it
    expect(() => q.enqueue('counting', 'c-1', '2')).not.toThrow()
    expect(q.size()).toBe(1)
    expect(q.usesMemoryFallback).toBe(true)

    // and the answer still reaches the server while the page is open
    const sent: string[] = []
    const report = await q.flush(async (a) => {
      sent.push(a.item_id)
    })
    expect(sent).toEqual(['c-1'])
    expect(report.flushed).toBe(1)
  })
})
