"""Explanation Generator — Acc.2 (Explainability), Module 5.

Called once per decision, in the same pipeline invocation that produced the
decision (ADR-002) — it consumes the same `EngineOutput.feature_trace` the
Decision Engine already computed, rather than re-deriving an explanation from
a proxy model after the fact. This is what distinguishes a CAAP explanation
from post-hoc explainability tooling.

Produces two explanations of the same event for two audiences from one
record: `decision_reason` (the affected party) and `regulatory_summary` (an
auditor) — plus `top_features`/`structured_explanation` for programmatic
consumers (the audit API, the dashboard).
"""

from __future__ import annotations

import datetime as dt
import uuid

from caap.core.constants import ConfidenceZone, ContributionDirection, DecisionOutput
from caap.models.explanation import Explanation
from caap.services.decision_engine import EngineOutput

_FEATURE_LABELS: dict[str, str] = {
    "years_experience_score": "years of professional experience",
    "skill_breadth_score": "breadth of listed technical skills",
    "education_score": "education level",
    "certification_score": "professional certifications",
    "portfolio_score": "presence of a portfolio",
    "seniority_score": "seniority indicated by prior job titles",
}


class ExplanationGenerator:
    def generate(
        self,
        *,
        decision_id: str,
        input_features: dict[str, float],
        engine_output: EngineOutput,
        decision_output: DecisionOutput,
        confidence_score: float,
        zone: ConfidenceZone,
        threshold_high: float,
        threshold_low: float,
        model_id: str,
        model_version: str,
        generated_at: dt.datetime,
    ) -> Explanation:
        top_features = [
            {
                "feature_name": trace.feature_name,
                "contribution_weight": round(trace.contribution_weight, 4),
                "direction": trace.direction.value,
            }
            for trace in engine_output.feature_trace
        ]

        structured_explanation = {
            "input_features": input_features,
            "feature_contributions": top_features,
            "raw_confidence": round(engine_output.raw_confidence, 4),
            "calibrated_confidence": round(confidence_score, 4),
            "confidence_zone": zone.value,
            "engine_raw_label": engine_output.label.value,
            "model_id": model_id,
            "model_version": model_version,
        }

        return Explanation(
            explanation_id=str(uuid.uuid4()),
            decision_id=decision_id,
            generated_at=generated_at,
            top_features=top_features,
            decision_reason=self._decision_reason(decision_output, engine_output),
            structured_explanation=structured_explanation,
            regulatory_summary=self._regulatory_summary(
                decision_output=decision_output,
                zone=zone,
                confidence_score=confidence_score,
                threshold_high=threshold_high,
                threshold_low=threshold_low,
                model_id=model_id,
                model_version=model_version,
            ),
        )

    def _decision_reason(self, decision_output: DecisionOutput, engine_output: EngineOutput) -> str:
        if decision_output == DecisionOutput.HUMAN_REVIEW:
            return (
                "Our system was not confident enough to make an automatic decision on this "
                "application, so it has been passed to a human reviewer instead of being "
                "decided automatically. This is a safeguard, not a rejection — a person will "
                "review your application directly."
            )

        top = engine_output.feature_trace[:3]
        driving = [t for t in top if t.direction != ContributionDirection.NEUTRAL]
        labels = [_FEATURE_LABELS.get(t.feature_name, t.feature_name) for t in driving]

        if decision_output == DecisionOutput.HIRE:
            if labels:
                return (
                    "Your application was moved forward, primarily reflecting strengths in: "
                    + ", ".join(labels)
                    + "."
                )
            return "Your application was moved forward."

        if labels:
            return (
                "Your application was not moved forward at this time, primarily reflecting: "
                + ", ".join(labels)
                + "."
            )
        return "Your application was not moved forward at this time."

    def _regulatory_summary(
        self,
        *,
        decision_output: DecisionOutput,
        zone: ConfidenceZone,
        confidence_score: float,
        threshold_high: float,
        threshold_low: float,
        model_id: str,
        model_version: str,
    ) -> str:
        return (
            f"Decision '{decision_output.value}' was produced by model '{model_id}' "
            f"version '{model_version}' with a calibrated confidence score of "
            f"{confidence_score:.4f}, falling in the {zone.value} confidence zone "
            f"(HIGH threshold: {threshold_high}, LOW/escalation floor: {threshold_low}, "
            f"in effect at decision time). "
            + (
                "This decision was made autonomously, without human review at decision time, "
                "consistent with the confidence zone's autonomy policy."
                if decision_output != DecisionOutput.HUMAN_REVIEW
                else "This decision was NOT made autonomously: the confidence score fell below "
                "the configured floor and was escalated to mandatory human review, per the "
                "system's Uncertainty Honesty policy (CAAP Acc.4)."
            )
        )
