"""Decision Pipeline — orchestrates every stage in the order the CAAP
architecture requires:

    Feature Extraction -> Decision Engine -> Confidence Engine -> Threshold Engine
        -> (LOW: Escalation Service | HIGH/MODERATE: pass through)
        -> Explanation Generator (Acc.2, always — even escalations get a basis)
        -> Decision Logger (Acc.1, append-only)

`run()` is the only path `POST /decisions` calls — it always engages the full
accountability layer. `run_without_accountability()` exists solely for the
Proposition 1 latency benchmark (ADR-005) and is never reachable from the
production decisions API.
"""

from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from caap.core.config import Settings
from caap.core.constants import ConfidenceZone, DecisionOutput
from caap.models.decision import Decision
from caap.schemas.decision import ResumeInput
from caap.services.confidence_engine import ConfidenceEngine
from caap.services.decision_engine import DecisionEngine
from caap.services.decision_logger import DecisionLogger
from caap.services.escalation_service import EscalationService
from caap.services.explanation_generator import ExplanationGenerator
from caap.services.feature_extraction import FeatureExtractionService
from caap.services.threshold_engine import ThresholdEngine


def _utcnow() -> dt.datetime:
    return dt.datetime.now(dt.UTC)


class DecisionPipeline:
    def __init__(
        self,
        *,
        feature_extraction: FeatureExtractionService,
        decision_engine: DecisionEngine,
        confidence_engine: ConfidenceEngine,
        threshold_engine: ThresholdEngine,
        escalation_service: EscalationService,
        explanation_generator: ExplanationGenerator,
        decision_logger: DecisionLogger,
        settings: Settings,
    ) -> None:
        self.feature_extraction = feature_extraction
        self.decision_engine = decision_engine
        self.confidence_engine = confidence_engine
        self.threshold_engine = threshold_engine
        self.escalation_service = escalation_service
        self.explanation_generator = explanation_generator
        self.decision_logger = decision_logger
        self.settings = settings

    async def run(self, session: AsyncSession, resume: ResumeInput) -> Decision:
        """Full production pipeline. Always engages Acc.1/Acc.2 logging."""
        decision_id = str(uuid.uuid4())
        await self._log_event(session, decision_id, "resume_received", _utcnow())

        features = self.feature_extraction.extract(resume)
        await self._log_event(session, decision_id, "features_extracted", _utcnow())

        engine_output = await self.decision_engine.decide(features)
        await self._log_event(session, decision_id, "decision_engine_evaluated", _utcnow())

        confidence_score = self.confidence_engine.calibrate(engine_output.raw_confidence)
        ctx = self.threshold_engine.classify(
            confidence_score,
            threshold_high=self.settings.confidence_threshold_high,
            threshold_low=self.settings.confidence_threshold_low,
        )
        await self._log_event(
            session, decision_id, f"threshold_classified:{ctx.zone.value}", _utcnow()
        )

        if ctx.zone == ConfidenceZone.LOW:
            escalation = self.escalation_service.escalate(
                confidence_score=confidence_score, threshold_low=ctx.threshold_low
            )
            decision_output = escalation.decision_output
            await self._log_event(
                session, decision_id, f"escalated:{escalation.reason}", escalation.escalated_at
            )
        else:
            decision_output = engine_output.label

        explanation_generated_at = _utcnow()
        explanation = self.explanation_generator.generate(
            decision_id=decision_id,
            input_features=features,
            engine_output=engine_output,
            decision_output=decision_output,
            confidence_score=confidence_score,
            zone=ctx.zone,
            threshold_high=ctx.threshold_high,
            threshold_low=ctx.threshold_low,
            model_id=self.decision_engine.model_id,
            model_version=self.decision_engine.model_version,
            generated_at=explanation_generated_at,
        )
        await self._log_event(session, decision_id, "explanation_generated", explanation_generated_at)

        decision = Decision(
            decision_id=decision_id,
            timestamp=explanation_generated_at,
            input_features=features,
            model_id=self.decision_engine.model_id,
            model_version=self.decision_engine.model_version,
            prompt_version=getattr(self.decision_engine, "prompt_version", None),
            pipeline_version=self.settings.pipeline_version,
            confidence_score=confidence_score,
            confidence_threshold_high=ctx.threshold_high,
            confidence_threshold_moderate=ctx.threshold_moderate,
            confidence_threshold_low=ctx.threshold_low,
            confidence_zone=ctx.zone.value,
            decision_output=decision_output.value,
            explanation_id=explanation.explanation_id,
            reviewer_id=None,
            supersedes_decision_id=None,
            created_at=_utcnow(),
        )
        result = await self.decision_logger.log_decision(session, decision=decision, explanation=explanation)
        await self._log_event(session, decision_id, "decision_logged", _utcnow())
        return result

    async def run_without_accountability(self, resume: ResumeInput) -> DecisionOutput:
        """Benchmark-only (ADR-005, Proposition 1): decision + confidence + threshold
        logic with NO explanation generation and NO logging. Used exclusively by
        GET /benchmark/latency to quantify the accountability layer's latency cost.
        Never call this from the production decisions path.
        """
        features = self.feature_extraction.extract(resume)
        engine_output = await self.decision_engine.decide(features)
        confidence_score = self.confidence_engine.calibrate(engine_output.raw_confidence)
        ctx = self.threshold_engine.classify(
            confidence_score,
            threshold_high=self.settings.confidence_threshold_high,
            threshold_low=self.settings.confidence_threshold_low,
        )
        if ctx.zone == ConfidenceZone.LOW:
            return DecisionOutput.HUMAN_REVIEW
        return engine_output.label

    async def _log_event(
        self, session: AsyncSession, decision_id: str, event: str, timestamp: dt.datetime
    ) -> None:
        await self.decision_logger.record_event(
            session, decision_id=decision_id, event=event, timestamp=timestamp
        )
