/**
 * Render smoke test.
 *
 * The build proves the app type-checks; this proves each screen actually
 * renders without throwing, which is what a white screen on demo day looks
 * like otherwise.
 */

import { renderToString } from 'react-dom/server'
import { describe, expect, it, vi } from 'vitest'
import { ApiClient } from './api/client'
import { ChildHomePage } from './pages/ChildHomePage'
import { LessonRunnerPage } from './pages/LessonRunnerPage'
import { LoginPage } from './pages/LoginPage'
import { TeacherDashboardPage } from './pages/TeacherDashboardPage'
import { PerfPanel } from './components/PerfPanel'
import { OfflineBadge } from './components/OfflineBadge'

/** Visible text only: React inserts <!-- --> between adjacent text nodes. */
function text(html: string): string {
  return html
    .replace(/<!--.*?-->/g, '')
    .replace(/<[^>]+>/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
}

function stubClient(): ApiClient {
  // effects do not run during server rendering, so no request is issued
  const queue = {
    size: () => 0,
    list: () => [],
    enqueue: vi.fn(),
    clear: vi.fn(),
    flush: async () => ({ flushed: 0, remaining: 0, failed: false }),
  }
  return new ApiClient('http://localhost:0', queue as unknown as ApiClient['queue'])
}

describe('screens render', () => {
  it('sign-in screen offers the platform name and the teacher entry', () => {
    const body = text(renderToString(<LoginPage client={stubClient()} onSignIn={() => {}} />))
    expect(body).toContain('PPDK Learning')
    expect(body).toContain('Who is learning today?')
    // the teacher entry is pinned to the corner and is the only way in for staff
    expect(body).toContain('Teacher')
  })

  it('child home greets the child by name', () => {
    const body = text(
      renderToString(
        <ChildHomePage
          client={stubClient()}
          childName="Adi"
          onOpenLesson={() => {}}
          onOpenProgress={() => {}}
        />,
      ),
    )
    expect(body).toContain('Adi')
    // chapters arrive in an effect, so a server render only promises the
    // greeting; the grouping itself is tested against the API
  })

  it('activity screen shows a loading state before the item arrives', () => {
    const body = text(
      renderToString(
        <LessonRunnerPage
          client={stubClient()}
          lessonId="counting"
          onExit={() => {}}
          onPendingChange={() => {}}
        />,
      ),
    )
    expect(body).toContain('Loading')
    expect(body).toContain('Back')
  })

  it('teacher dashboard renders its table headers', () => {
    const body = text(
      renderToString(<TeacherDashboardPage client={stubClient()} onExit={() => {}} />),
    )
    expect(body).toContain('Teacher dashboard')
    expect(body).toContain('Points')
    // completion is reported against each activity's real size, not just "solved"
    expect(body).toContain('Completion')
    // the teacher's view is organised by the same chapters the child sees
    expect(body).toContain('Chapters')
  })

  it('evidence panel exposes the latency budget', () => {
    const body = text(renderToString(<PerfPanel online pending={0} audioReady={false} />))
    expect(body).toContain('Evidence')
    expect(body).toContain('budget 100 ms')
    expect(body).toContain('tap an answer')
  })

  it('offline badge states the queue depth in plain words', () => {
    const offline = text(renderToString(<OfflineBadge online={false} pending={3} onFlush={() => {}} />))
    expect(offline).toContain('Offline')
    expect(offline).toContain('3 saved on this tablet')

    const online = text(renderToString(<OfflineBadge online pending={0} onFlush={() => {}} />))
    expect(online).toContain('Connected')
  })

  it('pending badge invites a manual retry when back online', () => {
    const body = text(renderToString(<OfflineBadge online pending={2} onFlush={() => {}} />))
    expect(body).toContain('2 waiting to sync')
  })
})
