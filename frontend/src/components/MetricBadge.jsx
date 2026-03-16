export default function MetricBadge({ label, value, tone = 'default' }) {
  return <span className={`badge ${tone}`}>{label} {value}</span>
}
