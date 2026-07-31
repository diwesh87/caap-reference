"""Custom SQLAlchemy column types.

SQLite has no native timezone-aware datetime storage: `DateTime(timezone=True)`
accepts aware datetimes on write but silently returns naive ones on read,
which breaks arithmetic between "now" (aware) and a value fetched from the
database (naive) — exactly the kind of subtle bug that would otherwise show
up only in appeal SLA / metrics calculations. `UTCDateTime` normalizes both
directions so every datetime that round-trips through the database is
timezone-aware UTC, consistently, regardless of backend.
"""

from __future__ import annotations

import datetime as dt

from sqlalchemy import DateTime
from sqlalchemy.types import TypeDecorator


class UTCDateTime(TypeDecorator):
    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: dt.datetime | None, dialect) -> dt.datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            value = value.replace(tzinfo=dt.UTC)
        return value.astimezone(dt.UTC)

    def process_result_value(self, value: dt.datetime | None, dialect) -> dt.datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=dt.UTC)
        return value.astimezone(dt.UTC)
