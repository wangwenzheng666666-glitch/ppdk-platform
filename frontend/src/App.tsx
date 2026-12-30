import { useCallback, useEffect, useMemo, useState } from 'react'
import { audio } from './audio/audioEngine'
import { OfflineBadge } from './components/OfflineBadge'
import { PerfPanel } from './components/PerfPanel'
import { ChildHomePage } from './pages/ChildHomePage'
import { ChildProgressPage } from './pages/ChildProgressPage'
import { LessonRunnerPage } from './pages/LessonRunnerPage'
import { LoginPage } from './pages/LoginPage'
import { TeacherDashboardPage } from './pages/TeacherDashboardPage'
import { loadSession, saveSession, type Session } from './state/session'
import { clientFromStoredSession } from './state/bootstrap'
import { useOnline } from './state/useOnline'

type Route =
  | { name: 'home' }
  | { name: 'lesson'; lessonId: string }
  | { name: 'progress' }
  | { name: 'teacher' }

export default function App() {
  const [session, setSession] = useState<Session | null>(() => loadSession())
  // The client must already carry the stored token when it is created. A
  // child's effect runs before its parent's, so a reload would fire the first
  // request without a token, receive 401, and clear the very session it was
  // trying to restore - every refresh signed the user out.
  const client = useMemo(clientFromStoredSession, [])
  const [route, setRoute] = useState<Route>({ name: 'home' })
  const [audioReady, setAudioReady] = useState(false)

  const online = useOnline(client)

  // keep the client's token in sync with the session
  useEffect(() => {
    client.setToken(session?.token ?? null)
    if (session?.role === 'teacher') setRoute({ name: 'teacher' })
    if (session?.role === 'child') setRoute({ name: 'home' })
  }, [client, session])

  // the audio graph is created on the first gesture; poll until it is running
  useEffect(() => {
    if (audioReady) return
    const id = window.setInterval(() => {
      if (audio.ready) {
        setAudioReady(true)
        window.clearInterval(id)
      }
    }, 300)
    return () => window.clearInterval(id)
  }, [audioReady])

  const signIn = useCallback((next: Session) => {
    saveSession(next)
    setSession(next)
  }, [])

  const signOut = useCallback(() => {
    // revoke on the server first, so the token cannot be replayed afterwards;
    // the local session is dropped whether or not that call gets through
    void client.signOut()
    saveSession(null)
    setSession(null)
    setRoute({ name: 'home' })
  }, [client])

  // a rejected token means the stored session is no longer usable
  useEffect(() => {
    client.onUnauthorized(() => {
      saveSession(null)
      setSession(null)
      setRoute({ name: 'home' })
    })
    return () => client.onUnauthorized(null)
  }, [client])

  const pendingChanged = useCallback(() => {
    // force the badge to re-read the queue length
    online.flushNow()
  }, [online])

  if (!session) {
    return <LoginPage client={client} onSignIn={signIn} />
  }

  return (
    <>
      <div
        style={{
          position: 'sticky',
          top: 0,
          zIndex: 10,
          display: 'flex',
          gap: 12,
          justifyContent: 'flex-end',
          alignItems: 'center',
          padding: '10px 20px',
          background: 'var(--bg)',
          borderBottom: '2px solid var(--border)',
        }}
      >
        <OfflineBadge
          online={online.online}
          pending={online.pending}
          onFlush={online.flushNow}
        />
        <button
          style={{ minHeight: 44, minWidth: 44, padding: '6px 14px', fontSize: 16 }}
          onClick={signOut}
        >
          Sign out
        </button>
      </div>

      {route.name === 'teacher' && (
        <TeacherDashboardPage
          client={client}
          onExit={() => setRoute({ name: 'home' })}
        />
      )}

      {route.name === 'home' && session.role === 'child' && (
        <ChildHomePage
          client={client}
          childName={session.name}
          onOpenLesson={(lessonId) => setRoute({ name: 'lesson', lessonId })}
          onOpenProgress={() => setRoute({ name: 'progress' })}
        />
      )}

      {route.name === 'progress' && session.role === 'child' && (
        <ChildProgressPage
          client={client}
          childName={session.name}
          onBack={() => setRoute({ name: 'home' })}
        />
      )}

      {route.name === 'home' && session.role === 'teacher' && (
        <TeacherDashboardPage
          client={client}
          onExit={() => setRoute({ name: 'home' })}
        />
      )}

      {route.name === 'lesson' && (
        <LessonRunnerPage
          client={client}
          lessonId={route.lessonId}
          onExit={() => setRoute({ name: 'home' })}
          onPendingChange={pendingChanged}
        />
      )}

      <div style={{ padding: '0 20px 20px' }}>
        <PerfPanel
          online={online.online}
          pending={online.pending}
          audioReady={audioReady}
        />
      </div>
    </>
  )
}
