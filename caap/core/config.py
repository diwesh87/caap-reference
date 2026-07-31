"""Central application configuration.

Every value that affects a CAAP accountability guarantee — confidence
thresholds (Acc.4), the appeal SLA (Acc.3), and model/pipeline identity
(Acc.1) — is defined here and loaded from environment variables, never
hardcoded at a call site. This is deliberate: the values in effect at
decision time are what get written into every decision record, so there
must be exactly one place they come from.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Database ---
    database_url: str = Field(
        default="sqlite+aiosqlite:///./data/caap.db",
        alias="CAAP_DATABASE_URL",
    )

    # --- Confidence zones (Module 2 / Acc.4) ---
    confidence_threshold_high: float = Field(default=0.85, alias="CAAP_CONFIDENCE_THRESHOLD_HIGH")
    confidence_threshold_low: float = Field(default=0.65, alias="CAAP_CONFIDENCE_THRESHOLD_LOW")

    # --- Contestability SLA (Module 6 / Acc.3) ---
    appeal_sla_hours: float = Field(default=72.0, alias="CAAP_APPEAL_SLA_HOURS")

    # --- Pipeline identity (Acc.1) ---
    # Model identity (model_id/model_version) is deliberately NOT here: per
    # ADR-004, those are properties of the DecisionEngine instance itself,
    # not global config — the pipeline reads them off the engine so a decision
    # always logs the identity of the engine that actually produced it.
    pipeline_version: str = Field(default="1.0.0", alias="CAAP_PIPELINE_VERSION")

    # --- Proposition test hooks (Module 9) ---
    benchmarks_enabled: bool = Field(default=False, alias="CAAP_BENCHMARKS_ENABLED")

    # --- API ---
    api_title: str = Field(default="CAAP Reference API", alias="CAAP_API_TITLE")
    cors_origins: str = Field(
        default="http://localhost:3000,http://localhost:5173", alias="CAAP_CORS_ORIGINS"
    )

    @field_validator("confidence_threshold_high", "confidence_threshold_low")
    @classmethod
    def _validate_probability(cls, value: float) -> float:
        if not 0.0 <= value <= 1.0:
            raise ValueError("confidence thresholds must be within [0.0, 1.0]")
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def model_post_init(self, __context: object, /) -> None:
        if self.confidence_threshold_low >= self.confidence_threshold_high:
            raise ValueError(
                "CAAP_CONFIDENCE_THRESHOLD_LOW must be strictly less than "
                "CAAP_CONFIDENCE_THRESHOLD_HIGH — the MODERATE zone would otherwise be empty "
                "or inverted, silently disabling human-review routing (Acc.4)."
            )


@lru_cache
def get_settings() -> Settings:
    """Process-wide settings singleton, used as a FastAPI dependency."""
    return Settings()
