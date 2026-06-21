// DeepClassify — WebSocket hook (实时状态推送)

import { useEffect, useRef, useCallback } from 'react'
import type { WsEvent } from '../types'

type Handler = (event: WsEvent) => void

export function useWebSocket(onEvent?: Handler) {
  const wsRef = useRef<WebSocket | null>(null)
  const onEventRef = useRef<Handler | undefined>(onEvent)
  onEventRef.current = onEvent

  const connect = useCallback(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const ws = new WebSocket(`${protocol}//${window.location.host}/ws`)

    ws.onopen = () => console.log('[WS] connected')
    ws.onmessage = (msg) => {
      try {
        const event: WsEvent = JSON.parse(msg.data)
        onEventRef.current?.(event)
      } catch {
        // ignore parse errors
      }
    }
    ws.onclose = () => {
      console.log('[WS] disconnected, reconnecting in 3s...')
      setTimeout(connect, 3000)
    }
    ws.onerror = () => ws.close()

    wsRef.current = ws
  }, [])

  useEffect(() => {
    connect()
    return () => wsRef.current?.close()
  }, [connect])

  return wsRef
}
