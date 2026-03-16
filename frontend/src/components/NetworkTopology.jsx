import { Satellite, TowerControl, Wifi, Rocket } from 'lucide-react'

function shipTone(ship) {
  if (ship.paused) return 'paused'
  if (ship.emergency > 0 && ship.emergency >= ship.warning) return 'danger'
  if (ship.warning > 0) return 'warning'
  return 'live'
}

export default function NetworkTopology({ state }) {
  const activeShips = state.fleet.filter((s) => !s.paused).length
  const totalSent = state.fleet.reduce((sum, s) => sum + s.sent, 0)
  const linkState = state.window_open ? 'open' : 'closed'

  return (
    <section className="topology panel">
      <div className="section-title-row">
        <div>
          <h2>LIVE NETWORK TOPOLOGY</h2>
          <div className="muted">sensor fleet → relay → ground station</div>
        </div>
        <div className={`topology-pill ${linkState}`}>{state.window_open ? 'WINDOW OPEN' : 'WINDOW CLOSED'}</div>
      </div>

      <div className="topology-stage">
        <div className="stars"></div>
        <div className="packet packet-a"></div>
        <div className="packet packet-b"></div>

        <div className="topology-column sensors-col">
          <div className="topology-node sensor-hub">
            <div className="node-core blue"><Rocket size={24} /></div>
            <div>
              <div className="node-title">Sensor Fleet</div>
              <div className="node-sub">Active {activeShips}/{state.fleet.length} • Sent {totalSent}</div>
            </div>
          </div>

          <div className="sensor-stack">
            {state.fleet.map((ship) => (
              <div key={ship.spacecraft_id} className={`sensor-mini ${shipTone(ship)}`}>
                <span className="sensor-orb"></span>
                <div>
                  <div className="sensor-name">{ship.spacecraft_id}</div>
                  <div className="sensor-meta">{ship.paused ? 'Paused' : `tick ${ship.last_tick || 0} • ${ship.last_type}`}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className={`topology-link ${linkState}`}>
          <div className="link-line"></div>
          <div className="link-label">uplink</div>
        </div>

        <div className="topology-column relay-col">
          <div className={`topology-node relay-node ${linkState}`}>
            <div className="node-core cyan pulse"><Satellite size={28} /></div>
            <div>
              <div className="node-title">{state.relay_id || 'SAT-LEO-01'}</div>
              <div className="node-sub">Queue {state.queue_size} • Forwarded {state.forwarded}</div>
            </div>
          </div>
          <div className="mini-metrics-grid">
            <div className="mini-metric"><span>Retry</span><strong>{state.retried}</strong></div>
            <div className="mini-metric"><span>Drop</span><strong>{state.dropped}</strong></div>
            <div className="mini-metric"><span>Loss</span><strong>{(state.loss_rate * 100).toFixed(0)}%</strong></div>
            <div className="mini-metric"><span>Loop</span><strong>{state.loop_delay.toFixed(2)}s</strong></div>
          </div>
        </div>

        <div className={`topology-link ${linkState}`}>
          <div className="link-line"></div>
          <div className="link-label">downlink</div>
        </div>

        <div className="topology-column ground-col">
          <div className="topology-node ground-node">
            <div className="node-core green"><TowerControl size={28} /></div>
            <div>
              <div className="node-title">Ground Station</div>
              <div className="node-sub">Delivered {state.delivered} • ACK {state.acked}</div>
            </div>
          </div>
          <div className="ground-health-row">
            <div className="health-ring">
              <span>{state.ground.delivery_health}%</span>
            </div>
            <div className="health-text">
              <div className="node-sub">Delivery Health</div>
              <div className="topology-status-line"><Wifi size={16} /> Avg Latency {state.avg_latency.toFixed(3)}s</div>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
