from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from src.safety_gate.execution_continuity_guard import (
    DeadManSwitch,
    GateVerdict,
    build_isolated_checkpoint,
)


@dataclass
class GatewayAuditBridge:
    """Nối DeadManSwitch (tầng gateway) và checkpoint tách biệt (tầng audit)."""

    dms: DeadManSwitch
    checkpoint_path: Path
    hmac_secret_key: str
    cancel_all_callback: Optional[Callable[[], None]] = None

    def pre_dispatch_check(self, now: Optional[float] = None) -> GateVerdict:
        verdict = self.dms.check(now=now)
        if not verdict.approved:
            if self.cancel_all_callback is not None:
                self.cancel_all_callback()
            return GateVerdict(
                False,
                "GATEWAY_DISCONNECT_CANCEL_ALL",
                {
                    "action": "CANCEL_ALL_PENDING_ORDERS",
                    "fail_closed": True,
                    "live_execution": False,
                },
            )
        return verdict

    def record_checkpoint(
        self,
        *,
        chain_head_hash: str,
        record_count: int,
    ) -> Dict[str, Any]:
        prev_hash: Optional[str] = None
        if self.checkpoint_path.exists():
            lines = [ln for ln in self.checkpoint_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
            if lines:
                prev_hash = json.loads(lines[-1]).get("checkpoint_hmac_sha256")

        entry = build_isolated_checkpoint(
            chain_head_hash=chain_head_hash,
            record_count=record_count,
            prev_checkpoint_hash=prev_hash,
            hmac_secret_key=self.hmac_secret_key,
        )
        self.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        with self.checkpoint_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, sort_keys=True) + "\n")
        return entry
