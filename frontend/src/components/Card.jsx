export default function Card({ title, value, subtitle, glow = false, rightLabel, children }) {
  return (
    <div className={`panel card ${glow ? 'glow' : ''}`}>
      <div className="card-head">
        <span>{title}</span>
        {rightLabel ? <span className="muted small">{rightLabel}</span> : null}
      </div>
      {value !== undefined ? <div className="big-value">{value}</div> : null}
      {subtitle ? <div className="muted">{subtitle}</div> : null}
      {children}
    </div>
  )
}
