// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest'
import { clientFromStoredSession } from './bootstrap'
import type { ApiClient } from '../api/client'

/**
 * A reload keeps the session in localStorage but builds a new ApiClient.
 * The first request of a child page therefore used to go out with no token,
 * return 401, and clear the stored session — every refresh signed the user out.
 */
function storedSession(token: string) {
  localStorage.setItem(
    'ppdk.session.v2',
    JSON.stringify({ token, userId: 'child-1', name: 'Adi', role: 'child' }),
  )
}

function captureFetch() {
  const calls: Array<{ url: string; headers: Record<string, string> }> = []
  const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
    calls.push({
      url: String(url),
      headers: { ...((init?.headers ?? {}) as Record<string, string>) },
    })
    return new Response('[]', { status: 200, headers: { 'Content-Type': 'application/json' } })
  })
  vi.stubGlobal('fetch', fetchMock)
  return calls
}

describe('client bootstrapped from a stored session', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    localStorage.clear()
  })

  it('sends the stored token on its very first request', async () => {
    storedSession('reload-token')
    const calls = captureFetch()

    const client: ApiClient = clientFromStoredSession()
    await client.listChapters()

    expect(calls).toHaveLength(1)
    expect(calls[0].url).toContain('/api/lessons/chapters')
    expect(calls[0].headers.Authorization).toBe('Bearer reload-token')
  })

  it('sends no Authorization header without a stored session', async () => {
    const calls = captureFetch()

    const client: ApiClient = clientFromStoredSession()
    await client.listChapters()

    expect(calls[0].headers.Authorization).toBeUndefined()
  })

  it('ignores a corrupt stored session instead of throwing', async () => {
    localStorage.setItem('ppdk.session.v2', '{not json')
    const calls = captureFetch()

    const client: ApiClient = clientFromStoredSession()
    await client.listChapters()

    expect(calls[0].headers.Authorization).toBeUndefined()
  })
})
