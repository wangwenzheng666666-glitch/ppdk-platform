import { useEffect, useState } from 'react'
import type { ApiClient } from '../api/client'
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
  'avatar-cat': '馃惐',
  'avatar-rabbit': '馃惏',
}

export function LoginPage({ client, onSignIn }: Props) {
  const [avatars, setAvatars] = useState<AvatarRow[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    client
      .loginAvatars()
      .then(setAvatars)
      .catch(() => setError('Cannot reach the server. Ask your teacher.'))
  }, [client])

  function pick(row: AvatarRow) {
    // audio is best-effort: it must never gate signing in
    void audio.unlock()
    audio.play('tap')
    onSignIn({ userId: row.user_id, name: row.name, role: 'child' })
  }

  function pickTeacher() {
    void audio.unlock()
    audio.play('tap')
    onSignIn({ userId: 'teacher-1', name: 'Cikgu Nurul', role: 'teacher' })
  }

  return (
    <div className="screen">
      <div className="topbar">
        <div>
          <h1 className="title">PPDK Learning</h1>
          <p className="subtitle">Who is learning today?</p>
        </div>
      </div>

      {error && <div className="feedback wrong">{error}</div>}

      <div className="lesson-grid">
        {avatars.map((row) => (
          <button
            key={row.user_id}
            className="lesson-card"
            onClick={() => pick(row)}
            aria-label={`Sign in as ${row.name}`}
          >
            <span style={{ fontSize: 64 }} aria-hidden="true">
              {AVATAR_GLYPH[row.avatar ?? ''] ?? '馃檪'}
            </span>
            <span className="name">{row.name}</span>
            <span className="skill">Tap your picture</span>
          </button>
        ))}
      </div>

      <div style={{ marginTop: 'auto', paddingTop: 24 }}>
        <button onClick={() => pickTeacher()}>Teacher sign in</button>
      </div>
    </div>
  )
}

