/**
 * Connection state plus the automatic queue drain.
 *
 * The browser fires `online` when connectivity returns; at that moment every
 * answer stored during the outage is replayed in order.
 */

import { useCallback, useEffect, useRef, useState } from 'react'
import type { ApiClient } from '../api/client'
import type { FlushReport } from '../api/offlineQueue'

export interface OnlineState {
  online: boolean
  pending: number
  lastFlush: FlushReport | null
  flushNow: () => void
}

export function useOnline(client: ApiClient): OnlineState {
  const [online, setOnline] = useState<boolean>(
    typeof navigator === 'undefined' ? true : navigator.onLine,
  )
  const [pending, setPending] = useState<number>(client.pendingCount)
  const [lastFlush, setLastFlush] = useState<FlushReport | null>(null)
  const syncing = useRef(false)

  const sync = useCallback(async () => {
    if (syncing.current) return
    syncing.current = true
    try {
      const report = await client.flushQueue()
      setLastFlush(report)
      setPending(client.pendingCount)
    } catch {
      setPending(client.pendingCount)
    } finally {
      syncing.current = false
    }
  }, [client])

  useEffect(() => {
    const onOnline = () => {
      setOnline(true)
      void sync()
    }
    const onOffline = () => setOnline(false)
    window.addEventListener('online', onOnline)
    window.addEventListener('offline', onOffline)
    return () => {
      window.removeEventListener('online', onOnline)
      window.removeEventListener('offline', onOffline)
    }
  }, [sync])

  // a timer catches the case where the event never fires (some smartboards)
  useEffect(() => {
    const id = window.setInterval(() => {
      setPending(client.pendingCount)
      if (navigator.onLine && client.pendingCount > 0) void sync()
    }, 4000)
    return () => window.clearInterval(id)
  }, [client, sync])

  return {
    online,
    pending,
    lastFlush,
    flushNow: () => {
      setPending(client.pendingCount)
      void sync()
    },
  }
}
