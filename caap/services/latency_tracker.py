"""In-process latency/throughput sampling for GET /metrics/caap's system metrics.

A ring buffer, not a persisted table: p50/p95/p99 latency and throughput are
operational telemetry, not part of the accountability record (Acc.1 only
requires per-decision timestamps, which live in DecisionEvent). Restarting
the process resets these — that's an acceptable trade-off for a reference
implementation; a production deployment would export this to a real metrics
backend (see docs/extension-guide.md, OpenTelemetry hook).
"""

from __future__ import annotations

import datetime as dt
from collections import deque


class LatencyTracker:
    def __init__(self, maxlen: int = 5000) -> None:
        self._samples: deque[tuple[dt.datetime, float]] = deque(maxlen=maxlen)

    def record(self, latency_ms: float, at: dt.datetime | None = None) -> None:
        self._samples.append((at or dt.datetime.now(dt.UTC), latency_ms))

    def percentiles(self) -> tuple[float, float, float]:
        if not self._samples:
            return 0.0, 0.0, 0.0
        latencies = sorted(sample[1] for sample in self._samples)

        def _pct(p: float) -> float:
            index = min(len(latencies) - 1, int(len(latencies) * p))
            return latencies[index]

        return _pct(0.50), _pct(0.95), _pct(0.99)

    def throughput_per_minute(self) -> float:
        if not self._samples:
            return 0.0
        cutoff = dt.datetime.now(dt.UTC) - dt.timedelta(minutes=1)
        return float(sum(1 for timestamp, _ in self._samples if timestamp >= cutoff))


# Process-wide singleton — recorded into by the /decisions route, read by
# the metrics route. See caap.api.main for how this is wired as a FastAPI
# dependency (the same instance every time, not a new tracker per request).
latency_tracker = LatencyTracker()
