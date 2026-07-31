const PERCENT_FIELDS = new Set([
  "audit_coverage_rate",
  "explanation_completeness",
  "confidence_floor_compliance",
  "average_confidence_score_7d",
  "escalation_rate",
  "appeal_rate",
  "audit_completeness",
]);

const TILES = [
  ["confidence_floor_compliance", "Confidence Floor Compliance", "critical"],
  ["audit_coverage_rate", "Audit Coverage Rate"],
  ["explanation_completeness", "Explanation Completeness"],
  ["audit_completeness", "Audit Completeness"],
  ["escalation_rate", "Escalation Rate"],
  ["appeal_rate", "Appeal Rate"],
  ["average_confidence_score_7d", "Avg Confidence (7d)"],
  ["contestation_response_time_hours", "Avg Appeal Response (h)"],
  ["latency_p95_ms", "Latency p95 (ms)"],
  ["throughput_per_minute", "Throughput (/min)"],
];

function formatValue(key, value) {
  if (value === undefined || value === null) return "—";
  if (PERCENT_FIELDS.has(key)) return `${(value * 100).toFixed(1)}%`;
  return Number.isInteger(value) ? value : value.toFixed(2);
}

export function MetricsPanel({ metrics, error }) {
  if (error) {
    return (
      <section className="panel">
        <h2>CAAP Metrics</h2>
        <p className="error">Could not load metrics: {error}</p>
      </section>
    );
  }
  if (!metrics) {
    return (
      <section className="panel">
        <h2>CAAP Metrics</h2>
        <p className="muted">Loading…</p>
      </section>
    );
  }

  return (
    <section className="panel">
      <h2>CAAP Metrics</h2>
      <div className="metrics-grid">
        {TILES.map(([key, label, variant]) => {
          const value = metrics[key];
          const isViolation = key === "confidence_floor_compliance" && value < 1.0;
          return (
            <div
              key={key}
              className={`metric-tile ${variant === "critical" ? "metric-tile--critical" : ""} ${
                isViolation ? "metric-tile--violation" : ""
              }`}
            >
              <span className="metric-value">{formatValue(key, value)}</span>
              <span className="metric-label">{label}</span>
              {isViolation && <span className="metric-warning">Acc.4 VIOLATION</span>}
            </div>
          );
        })}
      </div>
    </section>
  );
}
