import { useEffect, useState } from 'react'
import { ApiError, type ApiClient } from '../api/client'
import type { SessionPayload } from '../api/types'
import { audio } from '../audio/audioEngine'
import type { Session } from '../state/session'
import { avatarSrc } from '../avatar'

interface AvatarRow {
  user_id: string
  name: string
  avatar: string | null
}

interface Props {
  client: ApiClient
  onSignIn: (session: Session) => void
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

  /** Teacher entry, pinned to the top-left corner on both screens. */
  const teacherCorner = (
    <div className="topbar" style={{ justifyContent: 'flex-start' }}>
      <button
        onClick={() => {
          setTeacherMode((v) => !v)
          setError(null)
        }}
        style={{ minHeight: 64, padding: '10px 20px', fontSize: 17, fontWeight: 600 }}
        aria-label={teacherMode ? 'Back to the children sign-in' : 'Teacher sign in'}
      >
        {teacherMode ? '← Children' : '🔒 Teacher'}
      </button>
    </div>
  )

  if (teacherMode) {
    return (
      <div className="screen">
        {teacherCorner}
        <div>
          <h1 className="title">Teacher sign in</h1>
          <p className="subtitle">Account name and password</p>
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

          <button
            type="submit"
            className="primary"
            disabled={busy || !username || !password}
            style={{ minHeight: 88 }}
          >
            {busy ? 'Signing in…' : 'Sign in'}
          </button>
        </form>
      </div>
    )
  }

  return (
    <div className="screen">
      {teacherCorner}

      <div>
        <h1 className="title">PPDK Learning</h1>
        <p className="subtitle">Who is learning today?</p>
      </div>

      {error && (
        <div className="feedback wrong" role="alert">
          <span className="icon" aria-hidden="true">
            ↻
          </span>
          <span>{error}</span>
        </div>
      )}

      <div className="avatar-grid">
        {avatars.map((row) => {
          const src = avatarSrc(row.avatar)
          return (
            <button
              key={row.user_id}
              className="avatar-card"
              onClick={() => void pick(row)}
              aria-label={`Sign in as ${row.name}`}
            >
              {src ? (
                <img
                  className="avatar-photo"
                  src={src}
                  alt=""
                  width={200}
                  height={200}
                  draggable={false}
                />
              ) : (
                <span className="avatar-glyph" aria-hidden="true">
                  {'\u{1F642}'}
                </span>
              )}
              <span className="avatar-name">{row.name}</span>
              <span className="avatar-hint">Tap your picture</span>
            </button>
          )
        })}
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
