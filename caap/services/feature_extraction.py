"""Feature Extraction Service — first pipeline stage.

Converts a raw ResumeInput into a normalized FeatureSet: the value snapshot
that becomes `input_features` on the eventual decision record (Acc.1). This
is deliberately deterministic and rule-based, matching the reference Decision
Engine — see docs/extension-guide.md for how to replace it with, e.g., an
embedding-based extractor when the Decision Engine becomes LLM-backed.
"""

from __future__ import annotations

from caap.schemas.decision import ResumeInput

# Keyword lists are illustrative for a synthetic demo scenario, not a
# validated competency model.
_SENIOR_TITLE_KEYWORDS = ("senior", "lead", "principal", "staff", "manager", "head", "director")
_DEGREE_SCORES = {
    "none": 0.0,
    "high_school": 0.3,
    "associate": 0.5,
    "bachelor": 0.7,
    "master": 0.9,
    "phd": 1.0,
}


class FeatureExtractionService:
    """Deterministically derives a normalized FeatureSet from a ResumeInput."""

    def extract(self, resume: ResumeInput) -> dict[str, float]:
        return {
            "years_experience_score": self._years_experience_score(resume.years_experience),
            "skill_breadth_score": self._skill_breadth_score(resume.skills),
            "education_score": self._education_score(resume.education_level),
            "certification_score": self._certification_score(resume.certifications),
            "portfolio_score": 1.0 if resume.portfolio_url_present else 0.0,
            "seniority_score": self._seniority_score(resume.prior_titles),
        }

    @staticmethod
    def _years_experience_score(years: float) -> float:
        return max(0.0, min(years / 10.0, 1.0))

    @staticmethod
    def _skill_breadth_score(skills: list[str]) -> float:
        return max(0.0, min(len(skills) / 8.0, 1.0))

    @staticmethod
    def _education_score(education_level: str) -> float:
        return _DEGREE_SCORES.get(education_level.strip().lower().replace(" ", "_"), 0.4)

    @staticmethod
    def _certification_score(certifications: list[str]) -> float:
        return max(0.0, min(len(certifications) / 4.0, 1.0))

    @staticmethod
    def _seniority_score(prior_titles: list[str]) -> float:
        if not prior_titles:
            return 0.0
        hits = sum(
            1
            for title in prior_titles
            if any(keyword in title.lower() for keyword in _SENIOR_TITLE_KEYWORDS)
        )
        return max(0.0, min(hits / len(prior_titles), 1.0))
