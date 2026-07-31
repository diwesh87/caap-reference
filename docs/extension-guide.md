# Extension Guide

This reference implementation is deliberately built with replaceable seams. This guide covers the
seven extension points named in the original design brief — what's already hook-ready, and what a
real implementation would need to add.

## 1. LLM decision engine (swap rule-based for an LLM)

Implement the `DecisionEngine` protocol in [`caap/services/decision_engine.py`](../caap/services/decision_engine.py):

```python
class LLMEngineV1:
    model_id = "gpt-4o-recruitment-screen"   # or whatever your provider/model naming is
    model_version = "2026-01-15"             # pin this to something that changes when the prompt/model changes

    async def decide(self, features: dict[str, float]) -> EngineOutput:
        # Call your LLM provider (LiteLLM, the Anthropic/OpenAI SDKs, ...).
        # The response MUST include a feature-contribution trace, not just a
        # label — the Explanation Generator depends on it (ADR-002). If your
        # model can't natively produce per-feature attributions, derive them
        # from structured output (e.g. ask the model to return a JSON object
        # with per-factor scores, not just a final verdict).
        ...
```

Then wire it into `caap/api/dependencies.py::get_pipeline` in place of `RuleBasedEngineV1()`. Nothing
else changes — Confidence Engine, Threshold Engine, Escalation Service, Explanation Generator,
Decision Logger, and every API route are all engine-agnostic by construction
([ADR-004](../../caap-spec/adrs/ADR-004-model-version-abstraction.md)).

If the engine is LLM-backed, also populate `prompt_version` (already a field on the `Decision`
model, currently always `None` for the rule-based engine) so prompt changes are as traceable as
model changes.

**Calibration matters more here than for the rule-based engine.** An LLM's raw confidence signal
(token log-probabilities, a self-reported score, ...) is generally not a calibrated probability.
Update `ConfidenceEngine.calibrate()` to apply real calibration (Platt scaling, isotonic regression
fit against labeled outcomes) rather than the current identity function.

## 2. RAG-based explanation generation

`ExplanationGenerator` currently builds explanations from the Decision Engine's own feature-trace
output. To ground explanations in retrieved context (e.g. "similar approved candidates typically
had X"), inject a retriever into `ExplanationGenerator.__init__` and have `generate()` query it
before constructing `decision_reason`/`regulatory_summary`. Keep the constraint from
[ADR-002](../../caap-spec/adrs/ADR-002-decision-time-explanation.md): retrieval must happen
synchronously within the same pipeline call, not as a background/async enrichment step after the
decision is already logged.

## 3. MCP tool integration

To expose this system's capabilities (submit decision, check audit trail, file appeal) as MCP tools
for an agent, wrap the existing service methods — `DecisionPipeline.run`, `AuditService.reconstruct`,
`ContestabilityService.create_appeal` — as MCP tool handlers. They already take plain Python
arguments and return Pydantic-serializable objects; no service-layer changes needed, only an MCP
server adapter in a new `caap/mcp/` module.

## 4. Multi-model routing (different models per confidence zone)

Implement a `RoutingEngine` that itself satisfies the `DecisionEngine` protocol, but internally
dispatches to different underlying engines based on a first-pass cheap signal (e.g. a fast rule-based
pre-screen decides whether to escalate to a more expensive LLM call). The routing engine's own
`model_id`/`model_version` should reflect the *routing policy* version, while — if you want
per-decision visibility into which underlying model actually fired — extend `structured_explanation`
(already a free-form JSON field) to record it. Avoid overloading the top-level `model_id` field with
multiple models' identities; that field is meant to identify one accountable engine per decision.

## 5. Vector DB for similar-decision retrieval in contestability review

When a human reviews an appeal, showing them similar past decisions (and their outcomes) helps
consistency. Add a vector store keyed by `input_features`, populated at decision time (a new,
optional pipeline stage after the Decision Logger — writing to the vector store must not block or
be a precondition for the decision being logged, to avoid coupling Acc.1's core guarantee to an
optional retrieval feature). Surface similar decisions in `ContestabilityService.get_appeal` or a new
endpoint the dashboard's appeal-review view can call.

## 6. Streaming decisions via WebSocket

The dashboard currently polls `GET /decisions` every 5 seconds. To stream instead, add a WebSocket
route in `caap/api/routes/` that the Decision Logger publishes to after a successful `log_decision`
call (e.g. via an in-process pub/sub or a message queue if running multiple API instances). Keep the
publish step *after* the decision is durably logged, not before — a decision must never be
broadcast as complete before its Acc.1 record actually exists.

## 7. Postgres migration

Already most of the way there: `caap/database/session.py`'s `install_immutability_guards` has a
Postgres branch (PL/pgSQL trigger function) alongside the SQLite one, and every model uses standard
SQLAlchemy types with no SQLite-specific column types.

To migrate:

1. Set `CAAP_DATABASE_URL=postgresql+asyncpg://user:pass@host/db` and add `asyncpg` to dependencies.
2. Switch from `Base.metadata.create_all` (fine for a single schema version) to Alembic migrations —
   see [`caap/database/migrations/README.md`](../caap/database/migrations/README.md) for the
   append-only constraints that apply to any future migration touching `decisions`/`explanations`.
3. Re-run `install_immutability_guards()` after any migration that recreates those two tables.

No application code outside `caap/database/session.py` needs to change — the ORM layer is already
dialect-agnostic.
