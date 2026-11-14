/** Connection + queue badge. Children see a clear, non-technical message. */

interface Props {
  online: boolean
  pending: number
  onFlush: () => void
}

export function OfflineBadge({ online, pending, onFlush }: Props) {
  if (online && pending === 0) {
    return (
      <span className="badge" aria-live="polite">
        <span aria-hidden="true">●</span> Connected
      </span>
    )
  }
  if (!online) {
    return (
      <span className="badge offline" aria-live="polite">
        <span aria-hidden="true">⚠</span> Offline — {pending} saved on this tablet
      </span>
    )
  }
  return (
    <button className="badge" onClick={onFlush} aria-live="polite">
      <span aria-hidden="true">↻</span> {pending} waiting to sync — tap to retry
    </button>
  )
}
