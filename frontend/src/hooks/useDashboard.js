import { useEffect, useState } from 'react'

const initialState = {
  running: false,
  window_open: false,
  delivered: 0,
  forwarded: 0,
  retried: 0,
  dropped: 0,
  received: 0,
  acked: 0,
  avg_latency: 0,
  queue_size: 0,
  loss_rate: 0.04,
  loop_delay: 0.15,
  fleet: [],
  timeline: [],
  ground: { received: 0, acked: 0, delivery_health: 0 },
  terminal_feed: [],
}

export function useDashboard() {
  const [state, setState] = useState(initialState)

  useEffect(() => {
    const ws = new WebSocket('ws://127.0.0.1:8000/ws')
    ws.onmessage = (event) => {
      const payload = JSON.parse(event.data)
      if (payload.type === 'snapshot') setState(payload.data)
    }
    return () => ws.close()
  }, [])

  return state
}
