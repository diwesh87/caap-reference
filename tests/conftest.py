"""Shared pytest fixtures.

Every test runs against an isolated in-memory SQLite database (StaticPool
keeps one connection alive for the whole engine, so the in-memory DB survives
across multiple sessions within a single test) — no test ever touches
data/caap.db or any file on disk, and no test can pollute another.
"""

from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from caap.api.main import create_app
from caap.core.config import Settings, get_settings
from caap.database.base import Base
from caap.database.session import get_session, install_immutability_guards
from caap.pipeline.decision_pipeline import DecisionPipeline
from caap.services.confidence_engine import ConfidenceEngine
from caap.services.decision_engine import RuleBasedEngineV1
from caap.services.decision_logger import DecisionLogger
from caap.services.escalation_service import EscalationService
from caap.services.explanation_generator import ExplanationGenerator
from caap.services.feature_extraction import FeatureExtractionService
from caap.services.threshold_engine import ThresholdEngine


def make_test_settings(**overrides) -> Settings:
    values = {
        "CAAP_DATABASE_URL": "sqlite+aiosqlite:///:memory:",
        "CAAP_CONFIDENCE_THRESHOLD_HIGH": 0.85,
        "CAAP_CONFIDENCE_THRESHOLD_LOW": 0.65,
        "CAAP_APPEAL_SLA_HOURS": 72.0,
        "CAAP_PIPELINE_VERSION": "test-1.0.0",
        "CAAP_BENCHMARKS_ENABLED": False,
    }
    values.update(overrides)
    return Settings(**values)


@pytest.fixture
def settings() -> Settings:
    return make_test_settings()


@pytest_asyncio.fixture
async def engine():
    eng = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await install_immutability_guards(eng)
    yield eng
    await eng.dispose()


@pytest.fixture
def session_factory(engine):
    return async_sessionmaker(engine, expire_on_commit=False)


@pytest_asyncio.fixture
async def db_session(session_factory):
    async with session_factory() as session:
        yield session


@pytest.fixture
def pipeline(settings) -> DecisionPipeline:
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


def _build_client(session_factory, settings):
    app = create_app()

    async def _override_get_session():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = _override_get_session
    app.dependency_overrides[get_settings] = lambda: settings
    return app


@pytest_asyncio.fixture
async def app_client(session_factory, settings):
    app = _build_client(session_factory, settings)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def app_client_benchmarks_enabled(session_factory):
    benchmarks_settings = make_test_settings(CAAP_BENCHMARKS_ENABLED=True)
    app = _build_client(session_factory, benchmarks_settings)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


def strong_resume(ref: str = "R-STRONG") -> dict:
    return {
        "candidate_ref": ref,
        "years_experience": 12,
        "skills": ["python", "sql", "aws", "docker", "k8s", "ml", "react", "go"],
        "education_level": "master",
        "certifications": ["AWS-SA", "CKA"],
        "prior_titles": ["Senior Engineer", "Lead Engineer"],
        "portfolio_url_present": True,
    }


def unsuitable_resume(ref: str = "R-UNSUITABLE") -> dict:
    return {
        "candidate_ref": ref,
        "years_experience": 0,
        "skills": [],
        "education_level": "none",
        "certifications": [],
        "prior_titles": [],
        "portfolio_url_present": False,
    }


def borderline_resume(ref: str = "R-BORDERLINE") -> dict:
    return {
        "candidate_ref": ref,
        "years_experience": 3,
        "skills": ["python", "sql"],
        "education_level": "bachelor",
        "certifications": [],
        "prior_titles": ["Engineer"],
        "portfolio_url_present": False,
    }


def moderate_resume(ref: str = "R-MODERATE") -> dict:
    return {
        "candidate_ref": ref,
        "years_experience": 9,
        "skills": ["python", "sql", "aws", "docker", "k8s", "ml", "go"],
        "education_level": "master",
        "certifications": ["AWS-SA", "CKA", "PMP"],
        "prior_titles": ["Senior Engineer"],
        "portfolio_url_present": True,
    }
