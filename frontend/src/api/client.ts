/**
 * Thin API client.
 *
 * Three responsibilities beyond plain fetch:
 *  - signs in and keeps the **server-issued token**; requests carry it, the
 *    client never asserts who it is
 *  - turns a lost connection into a queued answer instead of a crash
 *  - replays that queue when the connection returns
 */

import { OfflineQueue, createDefaultQueue, type FlushReport } from './offlineQueue'
import type {
  AttemptOutcome,
  BankQuestion,
  Chapter,
  ChildReport,
  ChildRow,
  Item,
  LessonSummary,
  Me,
  MyProgress,
  SessionPayload,
  SummaryReport,
  TestView,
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
  private token: string | null = null
  private unauthorized: (() => void) | null = null

  constructor(
    private readonly baseUrl: string = '',
    public readonly queue: OfflineQueue = createDefaultQueue(),
  ) {}

  setToken(token: string | null): void {
    this.token = token
  }

  /**
   * Called when the server rejects the stored token.
   *
   * A token can stop working for reasons the client cannot see — the database
   * was reset, the session was revoked — and every request will then fail with
   * 401 while the interface still shows a signed-in user. Whoever owns the
   * session should sign out and send them back to the sign-in screen.
   */
  onUnauthorized(handler: (() => void) | null): void {
    this.unauthorized = handler
  }

  get hasToken(): boolean {
    return this.token !== null
  }

  get pendingCount(): number {
    return this.queue.size()
  }

  private headers(): Record<string, string> {
    const h: Record<string, string> = { 'Content-Type': 'application/json' }
    if (this.token) h['Authorization'] = `Bearer ${this.token}`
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
      // a 401 from a sign-in endpoint means "wrong password", not "expired"
      if (res.status === 401 && !path.startsWith('/api/login') && this.unauthorized) {
        this.token = null
        this.unauthorized()
      }
      throw new ApiError(res.status, detail)
    }
    if (res.status === 204) return undefined as T
    return (await res.json()) as T
  }

  // ------------------------------------------------------------- sign-in
  /** Public: the avatar tiles on the child sign-in screen. */
  loginAvatars(): Promise<Array<{ user_id: string; name: string; avatar: string | null }>> {
    return this.request('/api/login/avatars')
  }

  /** One tap, no typing. Stores the returned token. */
  async loginChild(userId: string): Promise<SessionPayload> {
    const payload = await this.request<SessionPayload>('/api/login/child', {
      method: 'POST',
      body: JSON.stringify({ user_id: userId }),
    })
    this.setToken(payload.token)
    return payload
  }

  /** Account name plus password. A wrong pair throws ApiError(401). */
  async loginTeacher(username: string, password: string): Promise<SessionPayload> {
    const payload = await this.request<SessionPayload>('/api/login/teacher', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    })
    this.setToken(payload.token)
    return payload
  }

  // ------------------------------------------------------------- reading
  /**
   * End the session on the server as well as in the browser.
   *
   * Best effort: if the network is down the local session is still cleared, and
   * the server row is simply left to expire. Never throws.
   */
  async signOut(): Promise<void> {
    try {
      await this.request<void>('/api/login/sign-out', { method: 'POST' })
    } catch {
      /* the caller clears the local session regardless */
    }
  }

  listLessons(): Promise<LessonSummary[]> {
    return this.request<LessonSummary[]>('/api/lessons')
  }

  // ------------------------------------------- teacher: the question bank
  /** Every question a teacher may put into a test. */
  bank(): Promise<BankQuestion[]> {
    return this.request<BankQuestion[]>('/api/dashboard/bank')
  }

  // ------------------------------------------------- teacher: tests
  listTests(): Promise<TestView[]> {
    return this.request<TestView[]>('/api/dashboard/tests')
  }

  createTest(input: {
    title: string
    question_ids: string[]
    child_ids: string[]
  }): Promise<TestView> {
    return this.request<TestView>('/api/dashboard/tests', {
      method: 'POST',
      body: JSON.stringify(input),
    })
  }

  async deleteTest(testId: string): Promise<void> {
    await this.request<void>(
      `/api/dashboard/tests/${encodeURIComponent(testId)}`,
      { method: 'DELETE' },
    )
  }

  /** Take a test back from one child; the record stays, revoked. */
  recallTest(testId: string, childId: string): Promise<TestView> {
    return this.request<TestView>(
      `/api/dashboard/tests/${encodeURIComponent(testId)}/recall`,
      { method: 'POST', body: JSON.stringify({ child_id: childId }) },
    )
  }

  /** The signed-in child's own progress. */
  myProgress(): Promise<MyProgress> {
    return this.request<MyProgress>('/api/me')
  }

  /** Activities grouped into the chapters the practice screen shows. */
  listChapters(): Promise<Chapter[]> {
    return this.request<Chapter[]>('/api/lessons/chapters')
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

  // ------------------------------------------------- teacher: rewards
  awardReward(childId: string, points: number, reason: string): Promise<{
    child_id: string
    points_awarded: number
    reward_total: number
  }> {
    return this.request('/api/dashboard/rewards', {
      method: 'POST',
      body: JSON.stringify({ child_id: childId, points, reason }),
    })
  }

  // ------------------------------------------------- teacher: reports
  summaryReport(): Promise<SummaryReport> {
    return this.request<SummaryReport>('/api/dashboard/reports')
  }

  childReport(childId: string): Promise<ChildReport> {
    return this.request<ChildReport>(
      `/api/dashboard/children/${encodeURIComponent(childId)}/report`,
    )
  }

  /**
   * Clear recorded answers, rewards and tasks.
   *
   * Accounts are never removed. ``childId`` null means every child, which is
   * what "reset the demo" needs.
   */
  resetData(childId: string | null): Promise<{
    scope: string
    answers_deleted: number
    rewards_deleted: number
    reward_events_deleted: number
    tests_deleted: number
  }> {
    return this.request('/api/dashboard/reset', {
      method: 'POST',
      body: JSON.stringify({ child_id: childId, confirm: true }),
    })
  }

  // ------------------------------------------------------------- writing
  /**
   * Submit one answer.
   *
   * A business rejection (401/403/404/409) is surfaced to the caller so the UI
   * can explain it. Only a *connection* problem is queued, because anything
   * else would be replayed and rejected again.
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
