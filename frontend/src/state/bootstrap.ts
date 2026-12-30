import { ApiClient } from '../api/client'
import { loadSession } from './session'

/**
 * A client that already carries the token of a stored session.
 *
 * On a reload the app has a session in localStorage but a brand-new ApiClient.
 * Child effects run before their parent's effect, so the first request went out
 * without a token, came back 401, and the "unauthorised" handler cleared the
 * session it was trying to restore — every refresh signed the user out.
 * Reading the token here happens before any component mounts.
 */
export function clientFromStoredSession(): ApiClient {
  const client = new ApiClient()
  const stored = loadSession()
  if (stored) client.setToken(stored.token)
  return client
}
