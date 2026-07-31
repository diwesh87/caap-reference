# caap-reference

## Cite This Work

Saxena, D. (2026). CAAP: Extending CAP-Inspired Architectural Reasoning
to Accountable AI. Zenodo. https://doi.org/10.5281/zenodo.21715614

BibTeX:
```bibtex
@misc{saxena2026caap,
  author    = {Saxena, Diwesh},
  title     = {CAAP: Extending CAP-Inspired Architectural Reasoning to Accountable AI},
  year      = {2026},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.21715614},
  url       = {https://doi.org/10.5281/zenodo.21715614}
}
```

> ## ⚠️ Disclaimer — read this first
>
> This repository demonstrates the **CAAP accountability architecture** using a simulated
> recruitment screening scenario.
>
> - It is **NOT** a production hiring tool.
> - It is **NOT** intended to make real decisions about real candidates.
> - It does **NOT** validate the CAAP theory — it demonstrates one possible architecture consistent
>   with it.
> - The sample dataset ([`data/synthetic_resumes.json`](data/synthetic_resumes.json)) is entirely
>   synthetic: no real people, no demographic data. See [`docs/dataset.md`](docs/dataset.md).
>
> Every component below maps explicitly to Acc.1, Acc.2, Acc.3, or Acc.4 as defined in
> [`caap-spec`](../caap-spec). This is a reference architecture demonstration, not a validated
> product and not a research result.

## What is CAAP?

CAAP (Consistency · Availability · Accountability · Partition Tolerance) is an architectural
framework that extends CAP-theorem-style reasoning to AI systems making consequential decisions
about people. Where CAP names an unavoidable trade-off between Consistency, Availability, and
Partition tolerance in distributed data systems, CAAP names a parallel trade-off for autonomous
decision systems: between keeping the system **available** (always producing a decision) and
keeping it **accountable** (every decision traceable, explained, contestable, and honestly qualified
by confidence) when part of the system fails.

This repository is the reference implementation of CAAP's four **Accountability** sub-properties —
**Acc.1 Traceability**, **Acc.2 Explainability**, **Acc.3 Contestability**, and **Acc.4 Uncertainty
Honesty** — built as a synthetic AI recruitment screening pipeline. It exists to show developers what
a CAAP-compliant AI system's architecture actually looks like in running code, not just in a paper.
See [`docs/caap-overview.md`](docs/caap-overview.md) for a longer plain-language introduction and
[`caap-spec/spec/caap-framework.md`](../caap-spec/spec/caap-framework.md) for the formal definitions.

## Quickstart

```bash
cp .env.example .env
docker compose up --build
python data/seed_db.py
```

- API + Swagger UI: http://localhost:8000/docs
- Dashboard: http://localhost:3000

See [`docs/quickstart.md`](docs/quickstart.md) for local (non-Docker) setup and a walkthrough of the
first few API calls to make.

## Architecture

### Figure 1 — Pipeline (lineage diagram)

```mermaid
graph TD
    Input[Resume Input] --> FeatureX[Feature Extraction Service]
    FeatureX --> DecisionEngine["Decision Engine<br/>(versioned, pluggable — ADR-004)"]
    DecisionEngine --> ConfidenceEngine[Confidence Engine]
    ConfidenceEngine --> ThresholdEngine["Threshold Engine<br/>(Acc.4 gate — ADR-003)"]

    ThresholdEngine -->|"confidence < floor"| Escalation["Human Escalation Service<br/>(Acc.4)"]
    ThresholdEngine -->|"confidence >= floor"| Explanation["Explanation Generator<br/>(Acc.2 — ADR-002)"]

    Escalation --> Logger
    Explanation --> Logger["Decision Logger<br/>(Acc.1, immutable — ADR-001)"]

    Logger --> AuditDB[(Audit Database<br/>append-only)]
    Logger --> Response[Final Response<br/>+ accountability record]

    AuditAPI["Audit Reconstruction API<br/>(Acc.1)"] --> AuditDB
    ContestAPI["Contestability API<br/>(Acc.3)"] --> AuditDB
    ContestAPI -.->|references| Logger

    MetricsSvc["CAAP Metrics Service<br/>(Acc.1-Acc.4)"] --> AuditDB
    MetricsSvc --> ContestAPI

    Dashboard[React Dashboard] --> AuditAPI
    Dashboard --> ContestAPI
    Dashboard --> MetricsSvc
```

### Figure 2 — Layer model

```
┌─────────────────────────────────────────────────────────┐
│  API layer (caap/api) — FastAPI routes, DI only            │
├─────────────────────────────────────────────────────────┤
│  Pipeline layer (caap/pipeline) — orchestration             │
├─────────────────────────────────────────────────────────┤
│  Service layer (caap/services) — one class per module,      │
│  independently testable, no HTTP knowledge                   │
├─────────────────────────────────────────────────────────┤
│  Model / Schema layer (caap/models, caap/schemas)            │
├─────────────────────────────────────────────────────────┤
│  Database layer (caap/database) — async engine + append-     │
│  only trigger installation                                    │
└─────────────────────────────────────────────────────────┘
```

Full detail, plus the sequence and decision-flow diagrams, in [`docs/architecture.md`](docs/architecture.md)
and [`docs/diagrams/`](docs/diagrams/).

## How each module maps to Acc.1–Acc.4

| Module | Acc.1 (Traceability) | Acc.2 (Explainability) | Acc.3 (Contestability) | Acc.4 (Uncertainty Honesty) |
|---|:-:|:-:|:-:|:-:|
| Decision Logger (`services/decision_logger.py`) | ✓ | — | — | — |
| Explanation Generator (`services/explanation_generator.py`) | — | ✓ | — | — |
| Contestability API (`api/routes/appeals.py`) | — | — | ✓ | — |
| Threshold Engine (`services/threshold_engine.py`) | — | — | — | ✓ |
| Escalation Service (`services/escalation_service.py`) | — | — | — | ✓ |
| Audit API (`api/routes/audit.py`) | ✓ | — | ✓ | — |
| Decision Engine (`services/decision_engine.py`) | ✓ | — | — | — |
| CAAP Metrics Service (`services/metrics_service.py`) | ✓ | ✓ | ✓ | ✓ |

## CAAP metrics

`GET /metrics/caap` exposes eight CAAP-specific metrics plus standard system telemetry (latency
percentiles, throughput). The most important one: **Confidence Floor Compliance** — the fraction of
sub-floor-confidence decisions that were correctly escalated rather than emitted autonomously. Its
target is **100%, always**; anything less is a live Acc.4 violation, not a quality issue. Full
formulas for every metric: [`caap-spec/spec/caap-metrics.md`](../caap-spec/spec/caap-metrics.md).

## Extension guide

The Decision Engine, Confidence Engine, and Explanation Generator are all designed to be swapped
independently — see [`docs/extension-guide.md`](docs/extension-guide.md) for how to replace the
rule-based engine with an LLM (via LiteLLM or a provider SDK) without touching the rest of the
pipeline, plus six other extension points (RAG explanations, MCP tools, multi-model routing, vector
retrieval for contestability review, WebSocket streaming, Postgres migration).

## The specification

This repository is *one implementation* of the CAAP Accountability contract. The contract itself —
JSON Schemas, an OpenAPI spec, formal Acc.1–Acc.4 definitions, and the ADRs behind every non-obvious
design decision — lives in [`../caap-spec`](../caap-spec), so teams building CAAP-compliant systems
in other languages have something to implement against besides this Python codebase.

## Proposition test hooks

The CAAP paper states two testable architectural propositions. This repo implements test hooks for
both, gated behind `CAAP_BENCHMARKS_ENABLED=true` (off by default — not production endpoints):

- **Proposition 1** (`GET /benchmark/latency`): accountability logging measurably increases decision
  latency.
- **Proposition 2** (`POST /benchmark/partition-simulation`): under partition (audit store
  unreachable), the system halts/escalates rather than emitting an unaccountable decision.

See [ADR-005](../caap-spec/adrs/ADR-005-proposition-test-hooks.md) and `tests/benchmarks/`.

## Testing

```bash
pytest --cov=caap --cov-report=term-missing
```

Includes dedicated compliance tests per Acc property (`tests/caap_compliance/`), run against the full
200-record synthetic dataset for Acc.4 in particular.

## Citation

If you use this reference implementation in academic work, please cite the CAAP paper (see "Cite
This Work" above) and reference [`caap-spec`](../caap-spec) for the formal specification.
