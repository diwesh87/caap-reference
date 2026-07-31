import { useCallback, useEffect, useState } from "react";
import { api, API_BASE } from "./api";
import { Disclaimer } from "./components/Disclaimer";
import { MetricsPanel } from "./components/MetricsPanel";
import { DecisionFeed } from "./components/DecisionFeed";
import { NewDecisionForm } from "./components/NewDecisionForm";
import { AuditTimelineModal } from "./components/AuditTimelineModal";
import "./App.css";

const POLL_INTERVAL_MS = 5000;
const TABS = [
  { id: "feed", label: "Decision Feed" },
  { id: "escalations", label: "Escalation Queue" },
];

function App() {
  const [decisions, setDecisions] = useState([]);
  const [decisionsError, setDecisionsError] = useState(null);
  const [loadingDecisions, setLoadingDecisions] = useState(true);
  const [metrics, setMetrics] = useState(null);
  const [metricsError, setMetricsError] = useState(null);
  const [activeTab, setActiveTab] = useState("feed");
  const [auditDecisionId, setAuditDecisionId] = useState(null);

  const refresh = useCallback(async () => {
    try {
      const data = await api.listDecisions(100);
      setDecisions(data);
      setDecisionsError(null);
    } catch (err) {
      setDecisionsError(err.message);
    } finally {
      setLoadingDecisions(false);
    }

    try {
      const m = await api.getCaapMetrics();
      setMetrics(m);
      setMetricsError(null);
    } catch (err) {
      setMetricsError(err.message);
    }
  }, []);

  useEffect(() => {
    refresh();
    const interval = setInterval(refresh, POLL_INTERVAL_MS);
    return () => clearInterval(interval);
  }, [refresh]);

  function handleCreated(decision) {
    setDecisions((prev) => [decision, ...prev]);
    refresh();
  }

  const escalations = decisions.filter((d) => d.decision_output === "HUMAN_REVIEW");

  return (
    <div className="app">
      <header className="app-header">
        <h1>CAAP Reference Dashboard</h1>
        <span className="muted small">API: {API_BASE}</span>
      </header>

      <Disclaimer />

      <MetricsPanel metrics={metrics} error={metricsError} />

      <NewDecisionForm onCreated={handleCreated} />

      <nav className="tabs">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            className={tab.id === activeTab ? "tab tab--active" : "tab"}
            onClick={() => setActiveTab(tab.id)}
          >
            {tab.label}
            {tab.id === "escalations" && ` (${escalations.length})`}
          </button>
        ))}
      </nav>

      {activeTab === "feed" && (
        <DecisionFeed
          decisions={decisions}
          loading={loadingDecisions}
          error={decisionsError}
          onViewAudit={setAuditDecisionId}
        />
      )}

      {activeTab === "escalations" && (
        <DecisionFeed
          title="Escalation Queue (HUMAN_REVIEW)"
          decisions={escalations}
          loading={loadingDecisions}
          error={decisionsError}
          onViewAudit={setAuditDecisionId}
          emptyText="No decisions currently awaiting human review."
        />
      )}

      {auditDecisionId && (
        <AuditTimelineModal decisionId={auditDecisionId} onClose={() => setAuditDecisionId(null)} />
      )}
    </div>
  );
}

export default App;
