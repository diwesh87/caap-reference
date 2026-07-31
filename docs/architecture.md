# Architecture

## Pipeline

Every decision flows through a fixed sequence of stages, orchestrated by
[`caap/pipeline/decision_pipeline.py`](../caap/pipeline/decision_pipeline.py):

```
Resume Input
    -> Feature Extraction Service
    -> Decision Engine (versioned — ADR-004)
    -> Confidence Engine
    -> Threshold Engine
        -> (confidence < floor) Human Escalation Service   [Acc.4]
        -> (confidence >= floor) pass through
    -> Explanation Generator (runs WITH the decision, not after — ADR-002)  [Acc.2]
    -> Decision Logger (append-only — ADR-001)  [Acc.1]
    -> Final response, with the full accountability record attached
```

Two properties of this pipeline are load-bearing, not incidental:

1. **The Threshold Engine's LOW branch has no path to `HIRE`/`REJECT`.** It is a hard branch in
   control flow (see [ADR-003](../../caap-spec/adrs/ADR-003-confidence-floor-enforcement.md)), not a
   confidence label attached to an otherwise-normal decision.
2. **The Explanation Generator runs before the Decision Logger, in the same call.** A decision is
   never written to the log without its explanation already existing — see
   [ADR-002](../../caap-spec/adrs/ADR-002-decision-time-explanation.md).

See [`diagrams/sequence-diagram.mmd`](diagrams/sequence-diagram.mmd) for the full request-to-response
sequence and [`diagrams/decision-flow.mmd`](diagrams/decision-flow.mmd) for the confidence-zone
routing logic specifically.

## Layer model

```
┌─────────────────────────────────────────────────────────┐
│  API layer (caap/api)                                    │
│  FastAPI routes — thin, no business logic, DI only        │
├─────────────────────────────────────────────────────────┤
│  Pipeline layer (caap/pipeline)                           │
│  Orchestrates services in the required order               │
├─────────────────────────────────────────────────────────┤
│  Service layer (caap/services)                            │
│  One class per module (Decision Engine, Confidence         │
│  Engine, Explanation Generator, ...) — independently        │
│  testable, no FastAPI/HTTP knowledge                        │
├─────────────────────────────────────────────────────────┤
│  Model / Schema layer (caap/models, caap/schemas)          │
│  SQLAlchemy ORM models (persistence) and Pydantic schemas   │
│  (validation/serialization) — kept separate so a change      │
│  to the API contract doesn't force a DB migration and        │
│  vice versa                                                  │
├─────────────────────────────────────────────────────────┤
│  Database layer (caap/database)                            │
│  Async engine/session + append-only trigger installation    │
└─────────────────────────────────────────────────────────┘
```

Dependencies point downward only: routes depend on services, services depend on models — never the
reverse. This is what makes every service independently unit-testable (see `tests/unit/`) without
spinning up the API or a real HTTP client.

See [`diagrams/component-diagram.mmd`](diagrams/component-diagram.mmd) for how every module maps to
the Acc property it's primarily responsible for, and
[`diagrams/deployment-diagram.mmd`](diagrams/deployment-diagram.mmd) for the Docker Compose topology.

## Why the Decision Logger is one class

`caap/services/decision_logger.py` is the *only* code path that writes to the `decisions` and
`explanations` tables. This isn't just tidiness — it means "does every write go through the ordering
and validation this class enforces?" is answerable by grepping for one class, not auditing every
caller across the codebase. See [ADR-001](../../caap-spec/adrs/ADR-001-immutable-audit-log.md).

## Extension points

The Decision Engine, Confidence Engine, and Explanation Generator are all designed to be replaced
independently — see [`extension-guide.md`](extension-guide.md) for how to swap the rule-based engine
for an LLM without touching anything else in the pipeline.
