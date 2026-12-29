"""Backwards-compatible AuditLedger facade backed by `core.audit_engine.AuditEngine`.

Preserves the v0.1 `AuditLedger` API while adding recursive secret scrubbing,
monotonic sequence gap detection, and Ed25519 signed checkpoints (Session 2).
"""

from __future__ import annotations

from core.audit_engine import AuditEngine


class AuditLedger(AuditEngine):
    """Compatibility alias preserving `AuditLedger(db_path=...)` callers."""


__all__ = ["AuditEngine", "AuditLedger"]
