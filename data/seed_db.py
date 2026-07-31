"""Loads data/synthetic_resumes.json through the real decision pipeline and
persists the resulting decisions — so a fresh `docker compose up` has a
populated decision feed, appeal queue, and CAAP metrics to look at instead of
an empty dashboard.

Run from the caap-reference/ directory (after the database has been
initialized, e.g. by starting the API once, or call init_db() here directly):
    python data/seed_db.py
"""

from __future__ import annotations

import asyncio
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from caap.core.config import get_settings  # noqa: E402
from caap.database.session import async_session_factory, init_db  # noqa: E402
from caap.pipeline.decision_pipeline import DecisionPipeline  # noqa: E402
from caap.schemas.decision import ResumeInput  # noqa: E402
from caap.services.confidence_engine import ConfidenceEngine  # noqa: E402
from caap.services.decision_engine import RuleBasedEngineV1  # noqa: E402
from caap.services.decision_logger import DecisionLogger  # noqa: E402
from caap.services.escalation_service import EscalationService  # noqa: E402
from caap.services.explanation_generator import ExplanationGenerator  # noqa: E402
from caap.services.feature_extraction import FeatureExtractionService  # noqa: E402
from caap.services.threshold_engine import ThresholdEngine  # noqa: E402

DATASET_PATH = Path(__file__).resolve().parent / "synthetic_resumes.json"


def _build_pipeline() -> DecisionPipeline:
    settings = get_settings()
    return DecisionPipeline(
        feature_extraction=FeatureExtractionService(),
        decision_engine=RuleBasedEngineV1(),
        confidence_engine=ConfidenceEngine(),
        threshold_engine=ThresholdEngine(),
        escalation_service=EscalationService(),
        explanation_generator=ExplanationGenerator(),
        decision_logger=DecisionLogger(),
        settings=settings,
    )


async def seed() -> None:
    await init_db()
    records = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    pipeline = _build_pipeline()

    outcomes: Counter[str] = Counter()
    zones: Counter[str] = Counter()

    for record in records:
        resume = ResumeInput.model_validate(
            {k: v for k, v in record.items() if not k.startswith("_")}
        )
        async with async_session_factory() as session:
            decision = await pipeline.run(session, resume)
        outcomes[decision.decision_output] += 1
        zones[decision.confidence_zone] += 1

    print(f"Seeded {len(records)} decisions.")
    print(f"Outcomes: {dict(outcomes)}")
    print(f"Confidence zones: {dict(zones)}")


if __name__ == "__main__":
    asyncio.run(seed())
