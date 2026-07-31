# API Reference

The authoritative, always-up-to-date contract is served live at `/docs` (Swagger UI) and
`/openapi.json` by the running application, and published statically at
[`caap-spec/spec/openapi.yaml`](../../caap-spec/spec/openapi.yaml). This page is a quick index, not
a duplicate of the schema — see those for full request/response shapes.

| Method | Path | Purpose | Acc property |
|---|---|---|---|
| POST | `/decisions` | Submit a resume, run the full pipeline, get a decision back | Acc.1, Acc.2, Acc.4 |
| GET | `/decisions` | Newest-first decision feed (dashboard listing view) | — |
| GET | `/decisions/{decision_id}` | Fetch one decision record verbatim | Acc.1 |
| GET | `/audit/{decision_id}` | Full accountability reconstruction | Acc.1 |
| POST | `/appeal` | File an appeal against a decision | Acc.3 |
| GET | `/appeal/{appeal_id}` | Fetch one appeal record | Acc.3 |
| PATCH | `/appeal/{appeal_id}/resolve` | Resolve an open appeal | Acc.3 |
| GET | `/appeal/metrics` | Aggregate contestability metrics | Acc.3 |
| GET | `/metrics/caap` | All CAAP compliance + system metrics | Acc.1–Acc.4 |
| GET | `/benchmark/latency` | Proposition 1 latency comparison (disabled by default) | — |
| POST | `/benchmark/partition-simulation` | Proposition 2 partition simulation (disabled by default) | — |
| GET | `/health` | Liveness check | — |

## Authentication

None. This is a reference/demo application; a real deployment would add authentication and
authorization in front of every endpoint above, particularly `/appeal/*/resolve` (should require a
reviewer role) and `/benchmark/*` (should never be reachable outside a benchmarking environment
regardless of the `CAAP_BENCHMARKS_ENABLED` flag).

## Error responses

- `404` — resource not found (`{"detail": "..."}`), raised for any `{decision_id}`/`{appeal_id}` that
  doesn't exist.
- `409` — conflict, currently only from resolving an already-resolved appeal.
- `422` — request validation failure (FastAPI/Pydantic default).
- `403` — benchmark endpoints when `CAAP_BENCHMARKS_ENABLED` is not `true`.

## Pagination

`GET /decisions` accepts `limit` (default 50, max 200) and `offset` query parameters.
