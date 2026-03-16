import { Activity, Orbit, Radio, Rocket, ShieldCheck } from 'lucide-react'
import NetworkTopology from './components/NetworkTopology'
import Card from './components/Card'
import MetricBadge from './components/MetricBadge'
import { useDashboard } from './hooks/useDashboard'
import { applyConfig, startSystem, stopSystem, toggleFleet } from './lib/api'
import { useMemo, useState } from 'react'

export default function App() {
  const state = useDashboard()
  const [lossRate, setLossRate] = useState(0.04)
  const [loopDelay, setLoopDelay] = useState(0.15)

  const missionStatus = state.running ? 'RUNNING' : 'IDLE'
  const relayWindow = state.window_open ? 'OPEN' : 'CLOSED'
  const healthLabel = useMemo(() => {
    if (state.ground.delivery_health >= 90) return 'healthy'
    if (state.ground.delivery_health >= 70) return 'moderate'
    return 'fragile'
  }, [state.ground.delivery_health])

  return (
    <div className="page-shell">
      <div className="dashboard-grid">
        <section className="hero panel">
          <div className="hero-badge">✨ Premium Demo • Mission QoS • Contact Window • Store-and-Forward</div>
          <h1>Spacetime Networking<br />Deluxe Control Center</h1>
          <p>
            Single-file mockup ที่แยกเป็นระบบ พร้อม dashboard สด, self-healing relay scheduling,
            priority-based forwarding, retry simulation, end-to-end latency และ timeline ตั้งแต่ CREATED ไปจนถึง ACKED
          </p>

          <div className="hero-cards four">
            <Card title="Mission Status" value={missionStatus} subtitle="ระบบจำลองภาพรวม" />
            <Card title="Relay Window" value={relayWindow} subtitle="หน้าต่างการสื่อสาร" />
            <Card title="Queue Size" value={state.queue_size} subtitle="จำนวน bundle ที่ค้างใน relay" />
            <Card title="Avg Latency" value={`${state.avg_latency.toFixed(3)}s`} subtitle="ปลายทางถึง ACK เฉลี่ย" glow />
          </div>
        </section>

        <section className="controls panel">
          <div className="section-title-row">
            <h2>Simulation Controls</h2>
            <span className="muted">one-click demo</span>
          </div>

          <div className="btn-row">
            <button className="soft-btn bright" onClick={() => startSystem()}>Start System</button>
            <button className="soft-btn pink" onClick={() => stopSystem()}>Stop System</button>
          </div>

          <label className="range-row">
            <div className="range-label"><span>Loss Rate</span><span>{lossRate.toFixed(2)}</span></div>
            <input type="range" min="0" max="0.5" step="0.01" value={lossRate} onChange={(e) => setLossRate(Number(e.target.value))} />
          </label>

          <label className="range-row">
            <div className="range-label"><span>Loop Delay</span><span>{loopDelay.toFixed(2)}</span></div>
            <input type="range" min="0.05" max="1" step="0.01" value={loopDelay} onChange={(e) => setLoopDelay(Number(e.target.value))} />
          </label>

          <button className="full-btn" onClick={() => applyConfig({ loss_rate: lossRate, loop_delay: loopDelay })}>Apply Config</button>

          <p className="muted tip">
            แนะนำ : กด Start แล้วปล่อยให้ระบบวิ่งสักครู่ จะเห็น queue, forwarding, retry, latency และ timeline เปลี่ยนแบบสด
          </p>
        </section>


        <NetworkTopology state={state} />

        <section className="stats-row">
          <Card title="Delivered" value={state.delivered} subtitle="ส่งถึง Ground สำเร็จ" />
          <Card title="Forwarded" value={state.forwarded} subtitle="ส่งออกจาก Relay" />
          <Card title="Retried" value={state.retried} subtitle="ลองส่งซ้ำ" />
          <Card title="Dropped" value={state.dropped} subtitle="ตกหลังเกิน max retry" />
        </section>

        <section className="fleet panel">
          <div className="section-title-row">
            <h2>Spacecraft Fleet</h2>
            <span className="muted">toggle sensor ได้ทันที</span>
          </div>

          <div className="fleet-list">
            {state.fleet.map((ship) => (
              <div key={ship.spacecraft_id} className="ship-card">
                <div>
                  <div className="ship-title-row">
                    <h3>{ship.spacecraft_id}</h3>
                    <div className={`status-dot ${ship.paused ? 'paused' : 'live'}`}></div>
                  </div>
                  <div className="muted">
                    sent {ship.sent} • temp {ship.last_temperature || 0}°C • volt {ship.last_voltage || 0}V • last {ship.last_type}
                  </div>
                </div>
                <button className="mini-btn" onClick={() => toggleFleet(ship.spacecraft_id)}>
                  {ship.paused ? 'Resume' : 'Pause'}
                </button>

                <div className="badge-row">
                  <MetricBadge label="nominal" value={ship.nominal} tone="green" />
                  <MetricBadge label="warning" value={ship.warning} tone="yellow" />
                  <MetricBadge label="emergency" value={ship.emergency} tone="red" />
                  <MetricBadge label="science" value={ship.science} tone="blue" />
                  <MetricBadge label="media" value={ship.media} tone="purple" />
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="ground panel">
          <div className="section-title-row">
            <h2>Ground Metrics</h2>
            <span className="muted">delivery {healthLabel}</span>
          </div>
          <div className="ground-grid">
            <Card title="Received" value={state.ground.received} />
            <Card title="ACKed" value={state.ground.acked} />
            <Card title="Health" value={`${state.ground.delivery_health}%`} />
          </div>
        </section>

        <section className="timeline panel">
          <div className="section-title-row">
            <h2>Live Timeline</h2>
            <span className="muted">CREATED → QUEUED → RETRY → ACKED</span>
          </div>
          <div className="timeline-list">
            {state.timeline.length === 0 ? (
              <div className="timeline-empty">
                <Orbit size={18} /> ยังไม่มี event ลองกด Start System
              </div>
            ) : state.timeline.map((item, index) => (
              <div className="timeline-item" key={`${item.ts}-${index}`}>
                <div className="timeline-icon"><Activity size={16} /></div>
                <div>
                  <div className="timeline-stage">{item.stage} • {item.node}</div>
                  <div className="timeline-message">{item.message}</div>
                </div>
              </div>
            ))}
          </div>
        </section>



        <section className="timeline panel">
          <div className="section-title-row">
            <h2>Terminal Feed</h2>
            <span className="muted">backend live logs</span>
          </div>
          <div className="timeline-list">
            {state.terminal_feed?.length === 0 ? (
              <div className="timeline-empty">ยังไม่มี log จาก backend</div>
            ) : state.terminal_feed.map((item, index) => (
              <div className="timeline-item" key={`${item.ts}-${index}-term`}>
                <div className="timeline-icon"><Radio size={16} /></div>
                <div>
                  <div className="timeline-stage">{item.prefix}</div>
                  <div className="timeline-message">{item.message}</div>
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="feature-strip panel">
          <div className="feature"><Rocket size={18} /><span>Mission QoS</span></div>
          <div className="feature"><Radio size={18} /><span>Store-and-Forward</span></div>
          <div className="feature"><ShieldCheck size={18} /><span>ACK & Retry Flow</span></div>
        </section>
      </div>
    </div>
  )
}
