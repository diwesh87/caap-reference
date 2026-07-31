"""Application-level exceptions.

Distinct exception types for accountability-invariant violations (as opposed
to ordinary not-found/validation errors) exist so that a violation of Acc.1
or Acc.4 fails loudly and distinctly in tests and logs, rather than surfacing
as a generic 500.
"""

from __future__ import annotations


class CaapError(Exception):
    """Base class for all application-raised errors."""


class ResourceNotFoundError(CaapError):
    """A requested decision, explanation, or appeal does not exist."""


class ImmutabilityViolationError(CaapError):
    """Raised if an UPDATE/DELETE against the append-only decision log is attempted.

    Acc.1 (Traceability, ADR-001) requires the decision log to be append-only.
    This exception is the application-layer signal; the database schema itself
    also enforces this via triggers, so this should only ever fire if application
    code attempts something the database would also reject.
    """


class UncertaintyHonestyViolationError(CaapError):
    """Raised if a code path attempts to emit HIRE/REJECT below the confidence floor.

    Acc.4 requires this to be structurally impossible (ADR-003). This exception
    exists as a defense-in-depth assertion, not the primary enforcement mechanism —
    the primary mechanism is that no code path reaches decision emission from the
    LOW zone in the first place.
    """


class AppealAlreadyResolvedError(CaapError):
    """Raised when attempting to resolve an appeal that is already RESOLVED."""


class BenchmarksDisabledError(CaapError):
    """Raised when a /benchmark/* endpoint is called with CAAP_BENCHMARKS_ENABLED=false."""
