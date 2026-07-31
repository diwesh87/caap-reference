import { DecisionCard } from "./DecisionCard";

export function DecisionFeed({ decisions, loading, error, onViewAudit, title = "Decision Feed", emptyText }) {
  return (
    <section className="panel">
      <h2>{title}</h2>
      {loading && !decisions.length && <p className="muted">Loading…</p>}
      {error && <p className="error">{error}</p>}
      {!loading && !error && decisions.length === 0 && (
        <p className="muted">{emptyText || "No decisions yet."}</p>
      )}
      <div className="decision-list">
        {decisions.map((d) => (
          <DecisionCard key={d.decision_id} decision={d} onViewAudit={onViewAudit} />
        ))}
      </div>
    </section>
  );
}
