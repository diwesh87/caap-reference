"""Decision Engine — versioned, pluggable interface (ADR-004).

Defines `DecisionEngine` as a `Protocol` so the engine can be swapped for an
LLM, RAG pipeline, or multi-model router without any other pipeline stage
changing — see docs/extension-guide.md. `model_id`/`model_version` are
properties of the engine instance and are written verbatim into every
decision record (Acc.1); they are never inferred from "whatever's deployed
now."

`RuleBasedEngineV1` is the reference implementation: a transparent, weighted
scoring rule over the normalized features produced by FeatureExtractionService.
It exists to make the pipeline runnable and its explanations legible, not to
model real hiring criteria — see docs/dataset.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar, Protocol

from caap.core.constants import ContributionDirection, DecisionOutput

_DIRECTION_EPSILON = 1e-9


@dataclass(frozen=True)
class FeatureContributionTrace:
    feature_name: str
    contribution_weight: float  # normalized magnitude, 0-1, sums to 1 across a decision
    direction: ContributionDirection


@dataclass(frozen=True)
class EngineOutput:
    label: DecisionOutput  # HIRE or REJECT — raw label, before the confidence floor gate
    raw_confidence: float  # 0-1, engine's own confidence signal, pre-calibration
    feature_trace: list[FeatureContributionTrace]


class DecisionEngine(Protocol):
    """Interface every decision engine implementation (rule-based, LLM, ...) satisfies."""

    model_id: str
    model_version: str

    async def decide(self, features: dict[str, float]) -> EngineOutput:
        """Produce a raw label, confidence signal, and feature-contribution trace."""
        ...


class RuleBasedEngineV1:
    """Reference Decision Engine: a fixed-weight linear rule over normalized features.

    weighted_sum = sum(weight_i * score_i), scores and weights both in [0, 1]
    with weights summing to 1, so weighted_sum is itself in [0, 1].

    label = HIRE if weighted_sum >= 0.5 else REJECT
    raw_confidence = distance of weighted_sum from the 0.5 decision boundary,
      scaled to [0, 1] — candidates near the boundary get low confidence,
      which is what drives them into the LOW zone for mandatory escalation.
    """

    model_id = "rule-based-v1"
    model_version = "1.0.0"

    _WEIGHTS: ClassVar[dict[str, float]] = {
        "years_experience_score": 0.30,
        "skill_breadth_score": 0.30,
        "education_score": 0.15,
        "certification_score": 0.10,
        "portfolio_score": 0.05,
        "seniority_score": 0.10,
    }

    async def decide(self, features: dict[str, float]) -> EngineOutput:
        missing = set(self._WEIGHTS) - set(features)
        if missing:
            raise ValueError(f"RuleBasedEngineV1 requires features {sorted(missing)}")

        weighted_sum = sum(self._WEIGHTS[name] * features[name] for name in self._WEIGHTS)
        label = DecisionOutput.HIRE if weighted_sum >= 0.5 else DecisionOutput.REJECT
        raw_confidence = min(abs(weighted_sum - 0.5) * 2.0, 1.0)

        deltas = {
            name: self._WEIGHTS[name] * (features[name] - 0.5) for name in self._WEIGHTS
        }
        total_magnitude = sum(abs(delta) for delta in deltas.values())

        trace = []
        for name, delta in sorted(deltas.items(), key=lambda kv: abs(kv[1]), reverse=True):
            if delta > _DIRECTION_EPSILON:
                direction = ContributionDirection.POSITIVE
            elif delta < -_DIRECTION_EPSILON:
                direction = ContributionDirection.NEGATIVE
            else:
                direction = ContributionDirection.NEUTRAL
            weight = abs(delta) / total_magnitude if total_magnitude > 0 else 0.0
            trace.append(
                FeatureContributionTrace(
                    feature_name=name, contribution_weight=weight, direction=direction
                )
            )

        return EngineOutput(label=label, raw_confidence=raw_confidence, feature_trace=trace)
