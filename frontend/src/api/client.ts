/**
 * Thin API client.
 *
 * Two responsibilities beyond plain fetch:
 *  - attaches the signed-in user id, because the backend re-checks the role
 *  - turns a lost connection into a queued answer instead of a crash, which is
 *    the offline-resilience behaviour Assignment 2 asks for
 */

import { OfflineQueue, createDefaultQueue, type FlushReport } from './offlineQueue'
import type {
  AttemptOutcome,
  ChildRow,
  Item,
  LessonSummary,
  Me,
} from './types'

export type SubmitResult =
  | { online: true; outcome: AttemptOutcome }
  | { online: false; queued: true }

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message)
  }
}

function isNetworkError(error: unknown): boolean {
  // fetch() rejects with TypeError when the request never reached the server
  return error instanceof TypeError
}

export class ApiClient {
  private userId: string | null = null

  constructor(
    private readonly baseUrl: string = '',
    public readonly queue: OfflineQueue = createDefaultQueue(),
  ) {}

  setUser(userId: string | null): void {
    this.userId = userId
  }

  get pendingCount(): number {
    return this.queue.size()
  }

  private headers(): Record<string, string> {
    const h: Record<string, string> = { 'Content-Type': 'application/json' }
    if (this.userId) h['X-User-Id'] = this.userId
    return h
  }

  private async request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const res = await fetch(`${this.baseUrl}${path}`, {
      ...init,
      headers: { ...this.headers(), ...(init.headers ?? {}) },
    })
    if (!res.ok) {
      let detail = res.statusText
      try {
        const body = await res.json()
        detail = (body as { detail?: string }).detail ?? detail
      } catch {
        /* keep statusText */
      }
      throw new ApiError(res.status, detail)
    }
    return (await res.json()) as T
  }

  listLessons(): Promise<LessonSummary[]> {
    return this.request<LessonSummary[]>('/api/lessons')
  }

  /** Public: the avatar tiles on the child sign-in screen. */
  loginAvatars(): Promise<Array<{ user_id: string; name: string; avatar: string | null }>> {
    return this.request('/api/login/avatars')
  }

  getItem(lessonId: string, index: number): Promise<Item> {
    return this.request<Item>(`/api/lessons/${lessonId}/items/${index}`)
  }

  me(): Promise<Me> {
    return this.request<Me>('/api/dashboard/me')
  }

  dashboardChildren(): Promise<ChildRow[]> {
    return this.request<ChildRow[]>('/api/dashboard/children')
  }

  /**
   * Submit one answer.
   *
   * A business rejection (403/404/409) is surfaced to the caller so the UI can
   * explain it.  Only a *connection* problem is queued, because anything else
   * would be replayed and rejected again.
   */
  async submitAttempt(
    lessonId: string,
    itemId: string,
    answer: string,
  ): Promise<SubmitResult> {
    if (typeof navigator !== 'undefined' && navigator.onLine === false) {
      this.queue.enqueue(lessonId, itemId, answer)
      return { online: false, queued: true }
    }
    try {
      const outcome = await this.request<AttemptOutcome>('/api/attempts', {
        method: 'POST',
        body: JSON.stringify({ lesson_id: lessonId, item_id: itemId, answer }),
      })
      return { online: true, outcome }
    } catch (error) {
      if (isNetworkError(error)) {
        this.queue.enqueue(lessonId, itemId, answer)
        return { online: false, queued: true }
      }
      throw error
    }
  }

  /** Replay everything stored while offline. Safe to call when the queue is empty. */
  flushQueue(): Promise<FlushReport> {
    return this.queue.flush(async (attempt) => {
      await this.request<AttemptOutcome>('/api/attempts', {
        method: 'POST',
        body: JSON.stringify({
          lesson_id: attempt.lesson_id,
          item_id: attempt.item_id,
          answer: attempt.answer,
        }),
      })
    })
  }
}
