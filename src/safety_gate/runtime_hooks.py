from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple

from src.safety_gate.execution_continuity_guard import DeadManSwitch
from src.safety_gate.gateway_audit_hooks import GatewayAuditBridge


def build_default_audit_bridge(
    *,
    timeout_sec: float = 5.0,
    checkpoint_path: Path = Path("data/audit/checkpoints.jsonl"),
    cancel_all_callback: Optional[Callable[[], None]] = None,
) -> GatewayAuditBridge:
    secret = os.environ.get("JUESHEN_AUDIT_HMAC_KEY", "local-dev-audit-key")
    return GatewayAuditBridge(
        dms=DeadManSwitch(timeout_sec=timeout_sec),
        checkpoint_path=checkpoint_path,
        hmac_secret_key=secret,
        cancel_all_callback=cancel_all_callback,
    )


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
