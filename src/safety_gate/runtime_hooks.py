from __future__ import annotations

import json
import os
import secrets
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple

from src.safety_gate.execution_continuity_guard import (
    DeadManSwitch,
    GateVerdict,
    verify_checkpoint_chain,
)
from src.safety_gate.gateway_audit_hooks import GatewayAuditBridge


def resolve_audit_hmac_key() -> str:
    env_key = os.environ.get("JUESHEN_AUDIT_HMAC_KEY", "").strip()
    if env_key:
        return env_key
    if os.environ.get("JUESHEN_ALLOW_EPHEMERAL_KEY") == "1":
        return secrets.token_hex(32)
    raise RuntimeError("JUESHEN_AUDIT_HMAC_KEY_REQUIRED")


def build_default_audit_bridge(
    *,
    timeout_sec: float = 5.0,
    checkpoint_path: Path = Path("data/audit/checkpoints.jsonl"),
    cancel_all_callback: Optional[Callable[[], None]] = None,
) -> GatewayAuditBridge:
    secret = resolve_audit_hmac_key()
    return GatewayAuditBridge(
        dms=DeadManSwitch(timeout_sec=timeout_sec),
        checkpoint_path=checkpoint_path,
        hmac_secret_key=secret,
        cancel_all_callback=cancel_all_callback,
    )


def verify_checkpoints_file(checkpoint_path: Path, hmac_secret_key: str) -> GateVerdict:
    if not checkpoint_path.exists():
        return GateVerdict(False, "CHECKPOINT_FILE_MISSING", {"path": str(checkpoint_path)})
    lines = [ln for ln in checkpoint_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    entries = [json.loads(ln) for ln in lines]
    return verify_checkpoint_chain(entries, hmac_secret_key=hmac_secret_key)


def guard_webhook_request(
    bridge: GatewayAuditBridge,
    payload: Dict[str, Any],
    *,
    now: Optional[float] = None,
) -> Tuple[int, Dict[str, Any]]:
    verdict = bridge.pre_dispatch_check(now=now)
    if not verdict.approved:
        return 503, {
            "status": "BLOCKED",
            "reason": verdict.reason,
            "fail_closed": True,
            "live_execution": False,
        }
    return 200, {
        "status": "ACCEPTED_PAPER_ONLY",
        "live_execution": False,
        "keys": sorted(payload.keys()),
    }
