/**
 * Server-Sent Events (SSE) Hook
 *
 * Connects to the backend SSE stream (/api/events/stream) and updates
 * React Query cache with real-time data updates.
 *
 * Features:
 * - Automatic connection on mount
 * - Updates 'status' query when status events received
 * - Invalidates 'alerts' query when new alerts arrive
 * - Automatic cleanup on unmount
 * - Error handling with console logging
 */

import { useEffect } from 'react'
import { useQueryClient } from '@tanstack/react-query'

const SSE_URL = 'http://localhost:8000/api/events/stream'

export function useSSE() {
  const queryClient = useQueryClient()

  useEffect(() => {
    // Create EventSource connection
    const eventSource = new EventSource(SSE_URL)

    // Handle 'status' events - update system status in cache
    eventSource.addEventListener('status', (event) => {
      try {
        const status = JSON.parse(event.data)
        queryClient.setQueryData(['status'], status)
        console.log('[SSE] Status updated:', status)
      } catch (error) {
        console.error('[SSE] Failed to parse status event:', error)
      }
    })

    // Handle 'new_alert' events - invalidate alerts query to trigger refetch
    eventSource.addEventListener('new_alert', (event) => {
      try {
        const alert = JSON.parse(event.data)
        console.log('[SSE] New alert received:', alert)

        // Invalidate alerts query to trigger refetch
        queryClient.invalidateQueries({ queryKey: ['alerts'] })

        // Could also show a toast notification here
        // toast.info(`New alert: ${alert.message}`)
      } catch (error) {
        console.error('[SSE] Failed to parse new_alert event:', error)
      }
    })

    // Handle connection open
    eventSource.addEventListener('open', () => {
      console.log('[SSE] Connection established to', SSE_URL)
    })

    // Handle connection errors
    eventSource.addEventListener('error', (event) => {
      console.error('[SSE] Connection error:', event)

      // EventSource automatically reconnects, but we log the error
      if (eventSource.readyState === EventSource.CLOSED) {
        console.error('[SSE] Connection closed')
      } else if (eventSource.readyState === EventSource.CONNECTING) {
        console.log('[SSE] Reconnecting...')
      }
    })

    // Cleanup: close EventSource on unmount
    return () => {
      console.log('[SSE] Closing connection')
      eventSource.close()
    }
  }, [queryClient])
}
