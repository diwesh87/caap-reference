import { useEffect, useState } from "react";
import { api } from "../api";

export function AuditTimelineModal({ decisionId, onClose }) {
  const [audit, setAudit] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    api
      .getAudit(decisionId)
      .then((data) => !cancelled && setAudit(data))
      .catch((err) => !cancelled && setError(err.message));
    return () => {
      cancelled = true;
    };
  }, [decisionId]);

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal__header">
          <h3>Audit reconstruction — {decisionId}</h3>
          <button onClick={onClose}>Close</button>
        </div>
        {error && <p className="error">{error}</p>}
        {!audit && !error && <p className="muted">Loading…</p>}
        {audit && (
          <>
            <h4>Timestamp chain</h4>
            <ol className="timeline">
              {audit.timestamp_chain.map((e, i) => (
                <li key={i}>
                  <span className="muted small">{new Date(e.timestamp).toLocaleString()}</span>{" "}
                  {e.event}
                </li>
              ))}
            </ol>

            <h4>Decision record</h4>
            <pre className="json-block">{JSON.stringify(audit.decision, null, 2)}</pre>

            <h4>Explanation</h4>
            <pre className="json-block">{JSON.stringify(audit.explanation, null, 2)}</pre>

            {audit.appeals.length > 0 && (
              <>
                <h4>Appeals ({audit.appeals.length})</h4>
                <pre className="json-block">{JSON.stringify(audit.appeals, null, 2)}</pre>
              </>
            )}

            {audit.human_review && (
              <>
                <h4>Human review</h4>
                <pre className="json-block">{JSON.stringify(audit.human_review, null, 2)}</pre>
              </>
            )}
          </>
        )}
      </div>
    </div>
  );
}
