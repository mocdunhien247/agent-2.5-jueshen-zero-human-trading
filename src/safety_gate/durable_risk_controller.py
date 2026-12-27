from __future__ import annotations
import hashlib, json, os, tempfile, threading
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Optional

class RiskRevisionConflictError(ValueError):
    pass

class CorruptRiskStateLockedError(RuntimeError):
    pass

@dataclass(frozen=True)
class DurableRiskState:
    revision: int
    status: str
    trading_halted: bool
    max_notional_usd: float
    reason: str
    updated_at_utc: str
    state_hash_sha256: str
    execution_mode: str = "PAPER_ONLY"
    live_execution: bool = False

class DurableRiskController:
    def __init__(self, state_path: str = "durable_risk_state.json", audit_callback: Optional[Callable[[str, dict[str, Any]], None]] = None):
        self.state_path = state_path
        self._audit_callback = audit_callback
        self._lock = threading.Lock()
        self._state = DurableRiskState(0, "LOCKED_CORRUPT", True, 0.0, "UNINITIALIZED_FAIL_CLOSED", datetime.now(timezone.utc).isoformat(), "")
        self._load_strict()

    @staticmethod
    def _compute_hash(rev: int, status: str, halted: bool, max_notional: float, reason: str, ts: str) -> str:
        raw = json.dumps({"revision": rev, "status": status, "trading_halted": halted, "max_notional_usd": max_notional, "reason": reason, "updated_at_utc": ts, "execution_mode": "PAPER_ONLY", "live_execution": False}, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def _atomic_write(self, state: DurableRiskState) -> None:
        parent = os.path.dirname(os.path.abspath(self.state_path))
        os.makedirs(parent, exist_ok=True)
        data = {"revision": state.revision, "status": state.status, "trading_halted": state.trading_halted, "max_notional_usd": state.max_notional_usd, "reason": state.reason, "updated_at_utc": state.updated_at_utc, "state_hash_sha256": state.state_hash_sha256, "execution_mode": "PAPER_ONLY", "live_execution": False}
        fd, tmp_path = tempfile.mkstemp(dir=parent, prefix=".risk_tmp_")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, self.state_path)
        finally:
            if os.path.exists(tmp_path):
                try: os.remove(tmp_path)
                except OSError: pass

    def _load_strict(self) -> None:
        with self._lock:
            now = datetime.now(timezone.utc).isoformat()
            if not os.path.exists(self.state_path):
                self._state = DurableRiskState(0, "LOCKED_CORRUPT", True, 0.0, "CORRUPT_STATE_FAIL_CLOSED: MISSING_FILE_NEVER_RESEED", now, "")
                return
            try:
                with open(self.state_path, "r", encoding="utf-8") as f: raw = json.load(f)
                rev, status, halted = int(raw["revision"]), str(raw["status"]), bool(raw["trading_halted"])
                max_notional, reason, ts, stored_hash = float(raw["max_notional_usd"]), str(raw["reason"]), str(raw["updated_at_utc"]), str(raw["state_hash_sha256"])
                if status not in ("NORMAL", "STOPPED", "LOCKED_CORRUPT") or self._compute_hash(rev, status, halted, max_notional, reason, ts) != stored_hash:
                    self._state = DurableRiskState(rev, "LOCKED_CORRUPT", True, 0.0, "CORRUPT_STATE_FAIL_CLOSED: HASH_OR_STATUS_INVALID", now, "")
                    return
                eff_halted = True if status != "NORMAL" else halted
                self._state = DurableRiskState(rev, status, eff_halted, 0.0 if eff_halted else max_notional, reason, ts, stored_hash)
            except Exception as exc:
                self._state = DurableRiskState(0, "LOCKED_CORRUPT", True, 0.0, f"CORRUPT_STATE_FAIL_CLOSED: {exc}", now, "")

    @property
    def state(self) -> DurableRiskState:
        return self._state

    def _emit_audit(self, event: str, detail: dict[str, Any]) -> None:
        if self._audit_callback:
            try: self._audit_callback(event, detail)
            except Exception: pass

    def emergency_stop(self, reason: str = "EMERGENCY_KILL_SWITCH") -> DurableRiskState:
        with self._lock:
            new_rev = self._state.revision + 1
            ts = datetime.now(timezone.utc).isoformat()
            next_status = "LOCKED_CORRUPT" if self._state.status == "LOCKED_CORRUPT" else "STOPPED"
            h = self._compute_hash(new_rev, next_status, True, 0.0, reason, ts)
            next_state = DurableRiskState(new_rev, next_status, True, 0.0, reason, ts, h)
            self._state = next_state
            try: self._atomic_write(next_state)
            except Exception: pass
        self._emit_audit("EMERGENCY_STOP", {"revision": new_rev, "reason": reason})
        return next_state

    def release_stop(self, expected_revision: int, max_notional_usd: float, reason: str = "OPERATOR_RELEASE") -> DurableRiskState:
        if max_notional_usd <= 0.0: raise ValueError("max_notional_usd must be positive")
        with self._lock:
            if self._state.status == "LOCKED_CORRUPT": raise CorruptRiskStateLockedError(f"FORBIDDEN_RELEASE_ON_CORRUPT_STATE: {self._state.reason}")
            if expected_revision != self._state.revision: raise RiskRevisionConflictError(f"RISK_REVISION_CONFLICT: expected {self._state.revision}, got {expected_revision}")
            new_rev = self._state.revision + 1
            ts = datetime.now(timezone.utc).isoformat()
            h = self._compute_hash(new_rev, "NORMAL", False, max_notional_usd, reason, ts)
            next_state = DurableRiskState(new_rev, "NORMAL", False, max_notional_usd, reason, ts, h)
            self._atomic_write(next_state)
            self._state = next_state
        self._emit_audit("RELEASE_STOP", {"revision": new_rev, "max_notional_usd": max_notional_usd, "reason": reason})
        return next_state

    def audited_recover(self, operator_id: str, audit_ticket: str, max_notional_usd: float = 100_000.0) -> DurableRiskState:
        if not operator_id.strip() or not audit_ticket.strip(): raise ValueError("operator_id and audit_ticket required")
        with self._lock:
            new_rev = self._state.revision + 1
            ts = datetime.now(timezone.utc).isoformat()
            reason = f"AUDITED_RECOVERY_STOPPED(op={operator_id},ticket={audit_ticket})"
            h = self._compute_hash(new_rev, "STOPPED", True, max_notional_usd, reason, ts)
            next_state = DurableRiskState(new_rev, "STOPPED", True, 0.0, reason, ts, h)
            self._atomic_write(next_state)
            self._state = next_state
        self._emit_audit("AUDITED_RECOVERY", {"revision": new_rev, "operator_id": operator_id, "ticket": audit_ticket})
        return next_state
