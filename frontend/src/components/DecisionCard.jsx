import { useState } from "react";
import { api } from "../api";

const ZONE_CLASS = { HIGH: "zone-high", MODERATE: "zone-moderate", LOW: "zone-low" };
const OUTPUT_CLASS = { HIRE: "output-hire", REJECT: "output-reject", HUMAN_REVIEW: "output-review" };

export function DecisionCard({ decision, onViewAudit }) {
  const [expanded, setExpanded] = useState(false);
  const [explanation, setExplanation] = useState(null);
  const [loadingExplanation, setLoadingExplanation] = useState(false);
  const [appealOpen, setAppealOpen] = useState(false);
  const [appealReason, setAppealReason] = useState("");
  const [appealContact, setAppealContact] = useState("");
  const [appealResult, setAppealResult] = useState(null);
  const [appealError, setAppealError] = useState(null);

  async function toggleExpand() {
    const next = !expanded;
    setExpanded(next);
    if (next && !explanation) {
      setLoadingExplanation(true);
      try {
        const audit = await api.getAudit(decision.decision_id);
        setExplanation(audit.explanation);
      } catch (err) {
        setExplanation({ decision_reason: `Failed to load: ${err.message}` });
      } finally {
        setLoadingExplanation(false);
      }
    }
  }

  async function submitAppeal(e) {
    e.preventDefault();
    setAppealError(null);
    try {
      const result = await api.createAppeal({
        decision_id: decision.decision_id,
        appellant_reason: appealReason,
        contact_reference: appealContact,
      });
      setAppealResult(result);
      setAppealOpen(false);
    } catch (err) {
      setAppealError(err.message);
    }
  }

  return (
    <div className="decision-card">
      <div className="decision-card__header">
        <span className={`badge ${OUTPUT_CLASS[decision.decision_output] || ""}`}>
          {decision.decision_output}
        </span>
        <span className={`badge badge--outline ${ZONE_CLASS[decision.confidence_zone] || ""}`}>
          {decision.confidence_zone} · {(decision.confidence_score * 100).toFixed(1)}%
        </span>
        <span className="muted small">{decision.model_id}@{decision.model_version}</span>
        <span className="muted small">{new Date(decision.timestamp).toLocaleString()}</span>
      </div>

      <div className="decision-card__actions">
        <button onClick={toggleExpand}>{expanded ? "Hide explanation" : "Show explanation"}</button>
        <button onClick={() => onViewAudit(decision.decision_id)}>Audit timeline</button>
        {!appealResult && (
          <button onClick={() => setAppealOpen((v) => !v)}>
            {appealOpen ? "Cancel appeal" : "File appeal"}
          </button>
        )}
        {appealResult && <span className="muted small">Appeal filed ({appealResult.status})</span>}
      </div>

      {expanded && (
        <div className="explanation-panel">
          {loadingExplanation && <p className="muted">Loading explanation…</p>}
          {explanation && (
            <>
              <p>{explanation.decision_reason}</p>
              {explanation.top_features && (
                <ul className="feature-list">
                  {explanation.top_features.map((f) => (
                    <li key={f.feature_name}>
                      <span className={`direction-${f.direction?.toLowerCase()}`}>
                        {f.direction === "POSITIVE" ? "+" : f.direction === "NEGATIVE" ? "−" : "·"}
                      </span>{" "}
                      {f.feature_name} ({(f.contribution_weight * 100).toFixed(0)}%)
                    </li>
                  ))}
                </ul>
              )}
              <details>
                <summary>Regulatory summary</summary>
                <p className="muted small">{explanation.regulatory_summary}</p>
              </details>
            </>
          )}
        </div>
      )}

      {appealOpen && (
        <form className="appeal-form" onSubmit={submitAppeal}>
          <textarea
            placeholder="Reason for contesting this decision"
            value={appealReason}
            onChange={(e) => setAppealReason(e.target.value)}
            required
          />
          <input
            placeholder="Contact reference"
            value={appealContact}
            onChange={(e) => setAppealContact(e.target.value)}
            required
          />
          <button type="submit">Submit appeal</button>
          {appealError && <p className="error small">{appealError}</p>}
        </form>
      )}
    </div>
  );
}
