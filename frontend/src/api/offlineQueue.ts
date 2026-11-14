/**
 * Offline resilience.
 *
 * When the tablet loses Wi-Fi the child must be able to keep working: answers
 * are written locally and replayed once the network returns.  Nothing is
 * dropped, and the order in which the child answered is preserved.
 *
 * The class takes a `Storage` and a `send` function so it can be driven from a
 * unit test without a browser or a server.  If storage itself is unavailable
 * (private mode, locked-down managed tablets) the queue degrades to memory:
 * the answers still reach the server as long as the page stays open, which is
 * far better than losing the interaction.
 */

import type { PendingAttempt } from './types'

const DEFAULT_KEY = 'ppdk.pending.v1'

export interface FlushReport {
  flushed: number
  remaining: number
  failed: boolean
}

export class OfflineQueue {
  /** Fallback used when localStorage refuses to read or write. */
  private memory: PendingAttempt[] = []
  private storageBroken = false

  constructor(
    private readonly storage: Storage,
    private readonly key: string = DEFAULT_KEY,
  ) {}

  private read(): PendingAttempt[] {
    if (this.storageBroken) return this.memory
    try {
      const raw = this.storage.getItem(this.key)
      if (!raw) return []
      const parsed = JSON.parse(raw)
      return Array.isArray(parsed) ? (parsed as PendingAttempt[]) : []
    } catch {
      // corrupted JSON keeps working; a throwing storage flips to memory mode
      try {
        this.storage.getItem(this.key)
      } catch {
        this.storageBroken = true
      }
      return this.memory
    }
  }

  private write(items: PendingAttempt[]): void {
    this.memory = items
    if (this.storageBroken) return
    try {
      this.storage.setItem(this.key, JSON.stringify(items))
    } catch {
      this.storageBroken = true
    }
  }

  get usesMemoryFallback(): boolean {
    return this.storageBroken
  }

  list(): PendingAttempt[] {
    return this.read()
  }

  size(): number {
    return this.read().length
  }

  enqueue(lessonId: string, itemId: string, answer: string): PendingAttempt {
    const attempt: PendingAttempt = {
      id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
      lesson_id: lessonId,
      item_id: itemId,
      answer,
      queuedAt: Date.now(),
    }
    this.write([...this.read(), attempt])
    return attempt
  }

  clear(): void {
    this.memory = []
    try {
      this.storage.removeItem(this.key)
    } catch {
      this.storageBroken = true
    }
  }

  /**
   * Replay queued answers in order.
   *
   * Stops at the first failure so ordering is never broken; the attempt that
   * failed stays at the head of the queue for the next flush.
   */
  async flush(send: (a: PendingAttempt) => Promise<void>): Promise<FlushReport> {
    const items = this.read()
    if (items.length === 0) return { flushed: 0, remaining: 0, failed: false }

    let flushed = 0
    let failed = false
    const remaining = [...items]

    while (remaining.length > 0) {
      const head = remaining[0]
      try {
        await send(head)
        remaining.shift()
        flushed += 1
      } catch {
        failed = true
        break
      }
    }

    this.write(remaining)
    return { flushed, remaining: remaining.length, failed }
  }
}

export function createDefaultQueue(): OfflineQueue {
  return new OfflineQueue(window.localStorage)
}
