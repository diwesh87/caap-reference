# CAAP Reference Dashboard (frontend)

A minimal React + Vite dashboard for `caap-reference`. Shows the decision feed, escalation queue,
per-decision explanations, appeal filing, audit timeline reconstruction, and live CAAP metrics.
No component library, no state management library — plain fetch calls against the backend API,
polled every 5 seconds.

Not a marketing page. See the top-level [`README.md`](../README.md) for the project overview and
disclaimer.

## Run

```bash
npm install
npm run dev
```

Requires the backend running (see `../README.md`'s quickstart) and `VITE_API_BASE_URL` pointing at
it — defaults to `http://localhost:8000`. Override via `.env.local`:

```
VITE_API_BASE_URL=http://localhost:8000
```

## Structure

```
src/
  api.js                       Thin fetch wrapper for every backend endpoint
  App.jsx                      Layout, polling, tab state
  components/
    Disclaimer.jsx              Prominent demonstration-only banner
    MetricsPanel.jsx            Live CAAP metrics tiles (Acc.1-4)
    DecisionFeed.jsx            List of DecisionCard, used for both the main feed and escalation queue
    DecisionCard.jsx            Per-decision badge, expandable explanation, appeal form
    NewDecisionForm.jsx         Manually submit a synthetic resume through the live pipeline
    AuditTimelineModal.jsx      Full Acc.1 reconstruction (GET /audit/{id}) in a modal
```
