from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import threading
from dataclasses import dataclass
from datetime import datetime, timezone

class RiskRevisionConflictError(ValueError):
    """Raised when X-Risk-Revision does not match the current durable revision."""

@dataclass(frozen=True)
class DurableRiskSnapshot:
    revision: int
    stopped: bool
    max_notional_usd: float
    reason: str
    updated_at_utc: str
    state_hash_sha256: str

class DurableRiskController:
    """
    Durable risk control plane inspired by Zero-Trust-Trader:
    - Starts stopped / fail-closed if state row is missing, unreadable, or tampered.
    - Never reseeds a missing row to clear an emergency stop.
    - Allows unconditional emergency stop; requires exact X-Risk-Revision to release or raise limits.
    """

    def __init__(self, db_path: str = "durable_risk_state.sqlite"):
        self.db_path = db_path
        self._lock = threading.Lock()
        self._cached = DurableRiskSnapshot(
            revision=0, stopped=True, max_notional_usd=0.0,
            reason="UNINITIALIZED_FAIL_CLOSED", updated_at_utc="", state_hash_sha256="",
        )
        self._load_or_lock()

    @staticmethod
    def _compute_hash(rev: int, stopped: bool, max_notional: float, reason: str, ts: str) -> str:
        raw = json.dumps(
            {"rev": rev, "stopped": stopped, "max_notional": max_notional, "reason": reason, "ts": ts},
            sort_keys=True, separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def _connect(self) -> sqlite3.Connection:
        parent = os.path.dirname(self.db_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=FULL;")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS risk_control_state (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                revision INTEGER NOT NULL,
                stopped INTEGER NOT NULL,
                max_notional_usd REAL NOT NULL,
                reason TEXT NOT NULL,
                updated_at_utc TEXT NOT NULL,
                state_hash_sha256 TEXT NOT NULL
            )
            """
        )
        conn.commit()
        return conn

    def _load_or_lock(self) -> None:
        with self._lock:
            if not os.path.exists(self.db_path):
                self._cached = DurableRiskSnapshot(
                    revision=0, stopped=True, max_notional_usd=0.0,
                    reason="MISSING_RISK_ROW_FAIL_CLOSED_NEVER_RESEED",
                    updated_at_utc=datetime.now(timezone.utc).isoformat(),
                    state_hash_sha256="",
                )
                return
            try:
                conn = self._connect()
                row = conn.execute(
                    "SELECT revision, stopped, max_notional_usd, reason, updated_at_utc, state_hash_sha256 "
                    "FROM risk_control_state WHERE id = 1"
                ).fetchone()
                conn.close()
                if row is None:
                    self._cached = DurableRiskSnapshot(
                        revision=0, stopped=True, max_notional_usd=0.0,
                        reason="EMPTY_RISK_TABLE_FAIL_CLOSED_NEVER_RESEED",
                        updated_at_utc=datetime.now(timezone.utc).isoformat(),
                        state_hash_sha256="",
                    )
                    return
                rev, stopped_int, max_notional, reason, ts, stored_hash = row
                stopped = bool(stopped_int)
                expected_hash = self._compute_hash(rev, stopped, max_notional, reason, ts)
                if expected_hash != stored_hash:
                    self._cached = DurableRiskSnapshot(
                        revision=rev, stopped=True, max_notional_usd=0.0,
                        reason="RISK_STATE_TAMPERED_FAIL_CLOSED",
                        updated_at_utc=datetime.now(timezone.utc).isoformat(),
                        state_hash_sha256="",
                    )
                    return
                self._cached = DurableRiskSnapshot(
                    revision=rev, stopped=stopped, max_notional_usd=max_notional,
                    reason=reason, updated_at_utc=ts, state_hash_sha256=stored_hash,
                )
            except Exception as exc:
                self._cached = DurableRiskSnapshot(
                    revision=0, stopped=True, max_notional_usd=0.0,
                    reason=f"RISK_DB_ERROR_FAIL_CLOSED: {exc}",
                    updated_at_utc=datetime.now(timezone.utc).isoformat(),
                    state_hash_sha256="",
                )

    @property
    def current(self) -> DurableRiskSnapshot:
        return self._cached

    def bootstrap_initial_stopped(self, max_notional_usd: float = 100_000.0) -> DurableRiskSnapshot:
        """Explicit one-time provisioning; starts in STOPPED state."""
        with self._lock:
            conn = self._connect()
            row = conn.execute("SELECT revision FROM risk_control_state WHERE id = 1").fetchone()
            if row is not None:
                conn.close()
                raise RuntimeError("ALREADY_PROVISIONED_NEVER_RESEED")
            ts = datetime.now(timezone.utc).isoformat()
            reason = "PROVISIONED_STOPPED_AWAITING_OWNER_RELEASE"
            h = self._compute_hash(1, True, max_notional_usd, reason, ts)
            conn.execute(
                "INSERT INTO risk_control_state VALUES (1, ?, 1, ?, ?, ?, ?)",
                (1, max_notional_usd, reason, ts, h),
            )
            conn.commit()
            conn.close()
            self._cached = DurableRiskSnapshot(1, True, max_notional_usd, reason, ts, h)
            return self._cached

    def trigger_emergency_stop(self, reason: str = "EMERGENCY_STOP") -> DurableRiskSnapshot:
        """Unconditional kill-switch; requires no X-Risk-Revision."""
        with self._lock:
            conn = self._connect()
            new_rev = self._cached.revision + 1
            ts = datetime.now(timezone.utc).isoformat()
            h = self._compute_hash(new_rev, True, 0.0, reason, ts)
            conn.execute(
                """
                INSERT INTO risk_control_state VALUES (1, ?, 1, 0.0, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    revision=excluded.revision, stopped=1, max_notional_usd=0.0,
                    reason=excluded.reason, updated_at_utc=excluded.updated_at_utc,
                    state_hash_sha256=excluded.state_hash_sha256
                """,
                (new_rev, reason, ts, h),
            )
            conn.commit()
            conn.close()
            self._cached = DurableRiskSnapshot(new_rev, True, 0.0, reason, ts, h)
            return self._cached

    def release_or_update(
        self, expected_revision: int, max_notional_usd: float, reason: str = "OWNER_RELEASED"
    ) -> DurableRiskSnapshot:
        """Requires exact X-Risk-Revision match to clear stop or modify notional limit."""
        if max_notional_usd <= 0.0:
            raise ValueError("max_notional_usd must be positive")
        with self._lock:
            if expected_revision != self._cached.revision:
                raise RiskRevisionConflictError(
                    f"STALE_RISK_REVISION: expected {self._cached.revision}, got {expected_revision}"
                )
            conn = self._connect()
            new_rev = self._cached.revision + 1
            ts = datetime.now(timezone.utc).isoformat()
            h = self._compute_hash(new_rev, False, max_notional_usd, reason, ts)
            conn.execute(
                """
                UPDATE risk_control_state SET
                    revision=?, stopped=0, max_notional_usd=?, reason=?, updated_at_utc=?, state_hash_sha256=?
                WHERE id = 1
                """,
                (new_rev, max_notional_usd, reason, ts, h),
            )
            if conn.total_changes == 0:
                conn.close()
                raise RuntimeError("MISSING_RISK_ROW_CANNOT_RELEASE_NEVER_RESEED")
            conn.commit()
            conn.close()
            self._cached = DurableRiskSnapshot(new_rev, False, max_notional_usd, reason, ts, h)
            return self._cached
