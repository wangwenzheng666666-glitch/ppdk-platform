import { useEffect, useState } from 'react'
import { ApiError, type ApiClient } from '../api/client'
import type { SessionPayload } from '../api/types'
import { audio } from '../audio/audioEngine'
import type { Session } from '../state/session'

interface AvatarRow {
  user_id: string
  name: string
  avatar: string | null
}

interface Props {
  client: ApiClient
  onSignIn: (session: Session) => void
}

const AVATAR_GLYPH: Record<string, string> = {
  'avatar-cat': '🐱',
  'avatar-rabbit': '🐰',
}

function toSession(payload: SessionPayload): Session {
  return {
    token: payload.token,
    userId: payload.user.user_id,
    name: payload.user.name,
    role: payload.user.role,
  }
}

export function LoginPage({ client, onSignIn }: Props) {
  const [avatars, setAvatars] = useState<AvatarRow[]>([])
  const [error, setError] = useState<string | null>(null)
  const [teacherMode, setTeacherMode] = useState(false)
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    client
      .loginAvatars()
      .then(setAvatars)
      .catch(() => setError('Cannot reach the server. Ask your teacher.'))
  }, [client])

  async function pick(row: AvatarRow) {
    // audio is best-effort: it must never gate signing in
    void audio.unlock()
    audio.play('tap')
    try {
      const payload = await client.loginChild(row.user_id)
      onSignIn(toSession(payload))
    } catch {
      setError('Could not sign in. Ask your teacher.')
    }
  }

  async function submitTeacher(e: React.FormEvent) {
    e.preventDefault()
    if (busy) return
    setBusy(true)
    setError(null)
    void audio.unlock()
    try {
      const payload = await client.loginTeacher(username.trim(), password)
      audio.play('success')
      onSignIn(toSession(payload))
    } catch (err) {
      audio.play('hint')
      setError(
        err instanceof ApiError && err.status === 401
          ? 'Account name or password is incorrect.'
          : 'Could not sign in. Check the server is running.',
      )
      setPassword('')
    } finally {
      setBusy(false)
    }
  }

  if (teacherMode) {
    return (
      <div className="screen">
        <div className="topbar">
          <div>
            <h1 className="title">Teacher sign in</h1>
            <p className="subtitle">Account name and password</p>
          </div>
        </div>

        {error && (
          <div className="feedback wrong" role="alert">
            <span className="icon" aria-hidden="true">
              ↻
            </span>
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={submitTeacher} style={{ display: 'grid', gap: 18, maxWidth: 520 }}>
          <label style={{ display: 'grid', gap: 8 }}>
            <span className="subtitle">Account name</span>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
              required
              style={inputStyle}
            />
          </label>

          <label style={{ display: 'grid', gap: 8 }}>
            <span className="subtitle">Password</span>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              required
              style={inputStyle}
            />
          </label>

          <button type="submit" className="primary" disabled={busy || !username || !password}>
            {busy ? 'Signing in…' : 'Sign in'}
          </button>

          <button type="button" onClick={() => { setTeacherMode(false); setError(null) }}>
            ← Back to children
          </button>
        </form>
      </div>
    )
  }

  return (
    <div className="screen">
      <div className="topbar">
        <div>
          <h1 className="title">PPDK Learning</h1>
          <p className="subtitle">Who is learning today?</p>
        </div>
      </div>

      {error && (
        <div className="feedback wrong" role="alert">
          <span className="icon" aria-hidden="true">
            ↻
          </span>
          <span>{error}</span>
        </div>
      )}

      <div className="lesson-grid">
        {avatars.map((row) => (
          <button
            key={row.user_id}
            className="lesson-card"
            onClick={() => void pick(row)}
            aria-label={`Sign in as ${row.name}`}
          >
            <span style={{ fontSize: 64 }} aria-hidden="true">
              {AVATAR_GLYPH[row.avatar ?? ''] ?? '🙂'}
            </span>
            <span className="name">{row.name}</span>
            <span className="skill">Tap your picture</span>
          </button>
        ))}
      </div>

      <div style={{ marginTop: 'auto', paddingTop: 24 }}>
        <button onClick={() => { setTeacherMode(true); setError(null) }}>
          Teacher sign in
        </button>
      </div>
    </div>
  )
}

const inputStyle: React.CSSProperties = {
  minHeight: 64,
  padding: '12px 16px',
  fontSize: 22,
  borderRadius: 16,
  border: '2px solid var(--border)',
  background: 'var(--surface)',
  color: 'var(--ink)',
  fontFamily: 'inherit',
}
