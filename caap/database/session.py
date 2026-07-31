"""Async database engine/session setup, and append-only enforcement (ADR-001).

`install_immutability_guards` is the load-bearing function in this module: it
installs database-level triggers that make UPDATE/DELETE against the
`decisions` and `explanations` tables fail, regardless of what application
code attempts. This is what turns "we don't write UPDATE statements against
this table" (a convention) into "the database refuses UPDATE statements
against this table" (a guarantee) — see caap-spec/adrs/ADR-001.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from caap.core.config import get_settings
from caap.database.base import Base
from caap.models import Appeal, Decision, DecisionEvent, Explanation, HumanReview  # noqa: F401

_APPEND_ONLY_TABLES = ("decisions", "explanations")

_SQLITE_TRIGGER_SQL = """
CREATE TRIGGER IF NOT EXISTS {table}_no_update
BEFORE UPDATE ON {table}
BEGIN
    SELECT RAISE(ABORT, '{table} is append-only: UPDATE not permitted (CAAP Acc.1, ADR-001)');
END;
"""

_SQLITE_DELETE_TRIGGER_SQL = """
CREATE TRIGGER IF NOT EXISTS {table}_no_delete
BEFORE DELETE ON {table}
BEGIN
    SELECT RAISE(ABORT, '{table} is append-only: DELETE not permitted (CAAP Acc.1, ADR-001)');
END;
"""

_POSTGRES_FUNCTION_SQL = """
CREATE OR REPLACE FUNCTION reject_mutation_{table}() RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION '% is append-only: % not permitted (CAAP Acc.1, ADR-001)', TG_TABLE_NAME, TG_OP;
END;
$$ LANGUAGE plpgsql;
"""

_POSTGRES_TRIGGER_SQL = """
DROP TRIGGER IF EXISTS {table}_no_mutation ON {table};
CREATE TRIGGER {table}_no_mutation
BEFORE UPDATE OR DELETE ON {table}
FOR EACH ROW EXECUTE FUNCTION reject_mutation_{table}();
"""


def _build_engine():
    settings = get_settings()
    connect_args = {}
    if settings.database_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
    return create_async_engine(settings.database_url, connect_args=connect_args)


engine = _build_engine()
async_session_factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def install_immutability_guards(target_engine: AsyncEngine | None = None) -> None:
    """Install DB-level triggers preventing UPDATE/DELETE on append-only tables.

    Dialect-aware: SQLite (the default store) uses RAISE(ABORT, ...) triggers;
    Postgres (the documented migration target) uses a PL/pgSQL trigger function.
    Both achieve the same guarantee — see ADR-001 — without relying on
    connection-level GRANT/REVOKE, which SQLite has no equivalent of.

    Accepts an explicit engine (defaulting to the module-level singleton) so
    the benchmark service can stand up an isolated scratch database with the
    same guarantees (Module 9 / ADR-005) without touching the real store.
    """
    target_engine = target_engine or engine
    dialect = target_engine.dialect.name
    async with target_engine.begin() as conn:
        if dialect == "sqlite":
            for table in _APPEND_ONLY_TABLES:
                await conn.exec_driver_sql(_SQLITE_TRIGGER_SQL.format(table=table))
                await conn.exec_driver_sql(_SQLITE_DELETE_TRIGGER_SQL.format(table=table))
        elif dialect == "postgresql":
            for table in _APPEND_ONLY_TABLES:
                await conn.exec_driver_sql(_POSTGRES_FUNCTION_SQL.format(table=table))
                await conn.exec_driver_sql(_POSTGRES_TRIGGER_SQL.format(table=table))
        else:
            raise RuntimeError(
                f"No immutability guard implementation for dialect '{dialect}'. "
                "Acc.1 requires append-only enforcement at the schema level — "
                "add a guard for this dialect before deploying against it."
            )


async def init_db() -> None:
    """Create all tables, then install immutability guards. Call once at startup."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await install_immutability_guards()


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding a request-scoped session."""
    async with async_session_factory() as session:
        yield session
