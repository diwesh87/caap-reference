# What is CAAP?

CAAP (Consistency · Availability · Accountability · Partition Tolerance) is an architectural
framework that extends CAP-theorem-style reasoning to AI systems that make consequential decisions
about people. Where CAP describes an unavoidable trade-off between Consistency, Availability, and
Partition tolerance in distributed data systems, CAAP names a parallel, sharper trade-off for
autonomous decision systems: between **Availability** (keep producing decisions) and
**Accountability** (keep every decision traceable, explainable, contestable, and honestly qualified
by confidence) when part of the system fails.

This repository implements and demonstrates the **Accountability** side of CAAP — four
sub-properties (Acc.1–Acc.4) that, taken together, define what it means for an autonomous decision
to be accountable rather than merely automated:

- **Acc.1 — Traceability**: every decision can be reconstructed later, from immutable records, independent of whatever model version is currently deployed.
- **Acc.2 — Explainability**: every decision comes with a plain-language basis, generated at decision time, not invented afterward by a different model looking at the output.
- **Acc.3 — Contestability**: every affected party has a real, bounded-time way to challenge a decision and get a substantive answer.
- **Acc.4 — Uncertainty Honesty**: the system never dresses up a low-confidence guess as a firm decision — below a floor, it defers to a human, full stop.

Formal definitions of each are in [`caap-spec/spec/caap-framework.md`](../../caap-spec/spec/caap-framework.md); this document is the plain-language version.

See the top-level [`README.md`](../README.md) for the required disclaimer, quickstart, and how each
module in this codebase maps to Acc.1–Acc.4.
