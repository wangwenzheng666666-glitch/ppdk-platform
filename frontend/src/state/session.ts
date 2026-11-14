/** Session is kept in localStorage so a tablet can be handed back and forth. */

export interface Session {
  /** Server-issued token; every request carries it. */
  token: string
  userId: string
  name: string
  role: 'child' | 'teacher'
}

const KEY = 'ppdk.session.v2'

export function loadSession(): Session | null {
  try {
    const raw = localStorage.getItem(KEY)
    if (!raw) return null
    const parsed = JSON.parse(raw) as Session
    if (!parsed?.token || !parsed?.userId || !parsed?.role) return null
    return parsed
  } catch {
    return null
  }
}

export function saveSession(session: Session | null): void {
  if (session === null) {
    localStorage.removeItem(KEY)
  } else {
    localStorage.setItem(KEY, JSON.stringify(session))
  }
}
