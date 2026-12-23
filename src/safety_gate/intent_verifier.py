from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any

@dataclass(frozen=True)
class BoundExecutionToken:
    intent_id: str
    human_policy_hash: str
    approved_action: str
    approved_notional_vnd: float
    binding_sha256: str
    is_valid: bool
    reject_reason: str = "OK"

def bind_and_verify_intent(
    human_constraints: dict[str, Any],
    ai_proposed_action: str,
    ai_proposed_notional_vnd: float,
    market_regime: str,
) -> BoundExecutionToken:
    """
    Khóa chặt ý định con người với hành động thực thi bằng mật mã SHA-256.
    Ngăn chặn AI 'hiểu ý nhưng làm trái lệnh' (Deceptive / Non-compliant Execution).
    """
    policy_raw = json.dumps(human_constraints, sort_keys=True)
    policy_hash = hashlib.sha256(policy_raw.encode("utf-8")).hexdigest()[:16]

    # 1. Cấm tuyệt đối hành động đi ngược trạng thái phòng hộ của con người
    allowed_actions = human_constraints.get("allowed_actions_by_regime", {}).get(market_regime, [])
    if ai_proposed_action not in allowed_actions:
        return BoundExecutionToken(
            intent_id="REJECTED",
            human_policy_hash=policy_hash,
            approved_action="BLOCKED_PRE_ACTION",
            approved_notional_vnd=0.0,
            binding_sha256="0" * 64,
            is_valid=False,
            reject_reason=f"INTENT_VIOLATION: Action '{ai_proposed_action}' forbidden in regime {market_regime}",
        )

    # 2. Cưỡng chế trần quy mô vốn của con người (AI không thể tự nới room)
    max_cap = float(human_constraints.get("max_notional_vnd", 0.0))
    if ai_proposed_notional_vnd > max_cap or ai_proposed_notional_vnd < 0:
        return BoundExecutionToken(
            intent_id="REJECTED",
            human_policy_hash=policy_hash,
            approved_action="BLOCKED_PRE_ACTION",
            approved_notional_vnd=0.0,
            binding_sha256="0" * 64,
            is_valid=False,
            reject_reason=f"CAP_VIOLATION: Proposed {ai_proposed_notional_vnd:,.0f} exceeds human limit {max_cap:,.0f}",
        )

    # 3. Cấp chứng chỉ băm SHA-256 ràng buộc bất biến giữa Ý định Con người & Lệnh thực thi
    payload = f"{policy_hash}|{market_regime}|{ai_proposed_action}|{ai_proposed_notional_vnd:.2f}"
    sig = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return BoundExecutionToken(
        intent_id=f"INTENT-{sig[:8].upper()}",
        human_policy_hash=policy_hash,
        approved_action=ai_proposed_action,
        approved_notional_vnd=ai_proposed_notional_vnd,
        binding_sha256=sig,
        is_valid=True,
        reject_reason="VERIFIED_COMPLIANT",
    )
