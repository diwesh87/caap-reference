"""Generates data/synthetic_resumes.json — 200 synthetic resumes across four
categories (strong / average / borderline / unsuitable), targeting a specific
confidence zone and decision outcome for each.

No real people. No demographic data. Every candidate_ref is a synthetic
"SYN-####" identifier. See docs/dataset.md for the full methodology.

Each candidate is generated from a category's target feature ranges, then
*verified* against the actual FeatureExtractionService + RuleBasedEngineV1 +
ConfidenceEngine + ThresholdEngine pipeline logic (not just hand-derived
math) before being accepted into the dataset — so the dataset is guaranteed
to exercise the zone it claims to, against the real reference engine, not
just against a spec description of it that might drift.

Run from the caap-reference/ directory:
    python data/generate_dataset.py
"""

from __future__ import annotations

import asyncio
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from caap.services.confidence_engine import ConfidenceEngine  # noqa: E402
from caap.services.decision_engine import RuleBasedEngineV1  # noqa: E402
from caap.services.feature_extraction import FeatureExtractionService  # noqa: E402
from caap.services.threshold_engine import ThresholdEngine  # noqa: E402
from caap.schemas.decision import ResumeInput  # noqa: E402

RANDOM_SEED = 20260731
CANDIDATES_PER_CATEGORY = 50
THRESHOLD_HIGH = 0.85
THRESHOLD_LOW = 0.65

_EDUCATION_LEVELS = ["none", "high_school", "associate", "bachelor", "master", "phd"]
_SKILL_POOL = [
    "python", "sql", "java", "go", "rust", "aws", "gcp", "azure", "docker",
    "kubernetes", "react", "typescript", "machine_learning", "data_engineering",
    "terraform", "ci_cd",
]
_CERT_POOL = ["AWS-SA", "CKA", "PMP", "CISSP", "GCP-PCA"]
_JUNIOR_TITLES = ["Engineer", "Analyst", "Associate Developer", "Coordinator"]
_SENIOR_TITLES = ["Senior Engineer", "Lead Engineer", "Staff Engineer", "Engineering Manager"]

_fx = FeatureExtractionService()
_engine = RuleBasedEngineV1()
_confidence = ConfidenceEngine()
_threshold = ThresholdEngine()

_CATEGORY_RANGES = {
    "strong": {
        "years_experience": (10, 20),
        "skill_count": (7, 10),
        "education_level": ["master", "phd"],
        "cert_count": (3, 5),
        "portfolio": [True],
        "titles": _SENIOR_TITLES,
    },
    "average": {
        "years_experience": (7, 10),
        "skill_count": (6, 8),
        "education_level": ["bachelor", "master"],
        "cert_count": (2, 4),
        "portfolio": [True],
        "titles": _SENIOR_TITLES + _JUNIOR_TITLES,
    },
    "borderline": {
        "years_experience": (2, 5),
        "skill_count": (3, 5),
        "education_level": ["associate", "bachelor"],
        "cert_count": (0, 2),
        "portfolio": [True, False],
        "titles": _JUNIOR_TITLES,
    },
    "unsuitable": {
        "years_experience": (0, 1),
        "skill_count": (0, 1),
        "education_level": ["none", "high_school"],
        "cert_count": (0, 0),
        "portfolio": [False],
        "titles": [],
    },
}

_EXPECTED_ZONE = {
    "strong": "HIGH",
    "average": "MODERATE",
    "borderline": "LOW",
    "unsuitable": "HIGH",
}


def _build_resume(rng: random.Random, index: int, category: str) -> ResumeInput:
    ranges = _CATEGORY_RANGES[category]
    years = rng.uniform(*ranges["years_experience"])
    skill_count = rng.randint(*ranges["skill_count"])
    cert_count = rng.randint(*ranges["cert_count"])
    titles = rng.sample(ranges["titles"], k=min(2, len(ranges["titles"]))) if ranges["titles"] else []

    return ResumeInput(
        candidate_ref=f"SYN-{category.upper()}-{index:04d}",
        years_experience=round(years, 1),
        skills=rng.sample(_SKILL_POOL, k=min(skill_count, len(_SKILL_POOL))),
        education_level=rng.choice(ranges["education_level"]),
        certifications=rng.sample(_CERT_POOL, k=min(cert_count, len(_CERT_POOL))),
        prior_titles=titles,
        portfolio_url_present=rng.choice(ranges["portfolio"]),
    )


async def _actual_zone(resume: ResumeInput) -> str:
    features = _fx.extract(resume)
    output = await _engine.decide(features)
    score = _confidence.calibrate(output.raw_confidence)
    ctx = _threshold.classify(score, threshold_high=THRESHOLD_HIGH, threshold_low=THRESHOLD_LOW)
    return ctx.zone.value


async def generate() -> list[dict]:
    rng = random.Random(RANDOM_SEED)
    dataset: list[dict] = []

    for category in _CATEGORY_RANGES:
        accepted = 0
        attempts = 0
        while accepted < CANDIDATES_PER_CATEGORY and attempts < CANDIDATES_PER_CATEGORY * 50:
            attempts += 1
            candidate = _build_resume(rng, accepted + 1, category)
            zone = await _actual_zone(candidate)
            if zone == _EXPECTED_ZONE[category]:
                record = candidate.model_dump()
                record["_expected_category"] = category
                record["_expected_confidence_zone"] = _EXPECTED_ZONE[category]
                dataset.append(record)
                accepted += 1
        if accepted < CANDIDATES_PER_CATEGORY:
            raise RuntimeError(
                f"Only generated {accepted}/{CANDIDATES_PER_CATEGORY} '{category}' candidates "
                f"landing in the expected zone after {attempts} attempts — widen the category's "
                "feature ranges in _CATEGORY_RANGES."
            )

    rng.shuffle(dataset)
    return dataset


def main() -> None:
    dataset = asyncio.run(generate())
    output_path = Path(__file__).resolve().parent / "synthetic_resumes.json"
    output_path.write_text(json.dumps(dataset, indent=2), encoding="utf-8")
    print(f"Wrote {len(dataset)} synthetic resumes to {output_path}")


if __name__ == "__main__":
    main()
