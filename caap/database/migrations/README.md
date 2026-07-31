# Migrations

v1 uses `caap.database.session.init_db()` (`Base.metadata.create_all` + immutability
trigger installation) rather than a migration tool — there is exactly one schema
version and the project ships as a fresh SQLite file per deployment.

**Before adding a second schema version**, switch to Alembic:

```bash
poetry add --group dev alembic
alembic init caap/database/migrations
```

Two constraints carry over from [ADR-001](../../../caap-spec/adrs/ADR-001-immutable-audit-log.md)
when you do:

1. Migrations against `decisions` or `explanations` may only **add** nullable
   columns or new tables — never `ALTER`/backfill existing rows in those two
   tables. A backfill is a mutation of history, which is exactly what the
   append-only guarantee exists to prevent.
2. Any Alembic migration that touches `decisions`/`explanations` DDL must
   re-run `install_immutability_guards()` afterwards (SQLite triggers don't
   survive a `CREATE TABLE ... AS SELECT`-style rebuild, which Alembic's
   SQLite batch mode uses for some `ALTER` operations).
