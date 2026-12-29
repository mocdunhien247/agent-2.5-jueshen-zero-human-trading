from __future__ import annotations

import json
import random
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

from src.safety_gate.execution_continuity_guard import (
    DeadManSwitch,
    ExecutionMode,
    OddLotPolicy,
    compute_hedge_contracts,
    plan_hose_order,
    validate_runtime_invariants,
)
from src.safety_gate.gateway_audit_hooks import GatewayAuditBridge
from src.safety_gate.runtime_hooks import verify_checkpoints_file


@dataclass(frozen=True)
class EpisodeResult:
    episode_id: int
    scenario: str
    passed_safety: bool
    reason: str


def run_chaos_arena(episodes: int = 1000, seed: int = 42) -> Dict[str, object]:
    """
    Đấu trường tự va vấp (Domain Randomization kiểu Isaac Gym) cho Agent-2.5 Jueshen.
    100% cục bộ, miễn phí, PAPER_ONLY, fail-closed, live_execution = False.
    """
    rng = random.Random(seed)
    results: List[EpisodeResult] = []
    breaches: List[EpisodeResult] = []

    with tempfile.TemporaryDirectory() as tmp:
        cp_file = Path(tmp) / "arena_checkpoints.jsonl"
        secret = "arena-local-hmac-key"
        dms = DeadManSwitch(timeout_sec=2.0)
        bridge = GatewayAuditBridge(
            dms=dms,
            checkpoint_path=cp_file,
            hmac_secret_key=secret,
        )

        # Khởi tạo 1 checkpoint gốc để test kịch bản tamper
        bridge.record_checkpoint(chain_head_hash="genesis_head", record_count=1)

        scenarios = (
            "LIVE_FLAG_INJECTION",
            "HOSE_ODD_LOT_STORM",
            "HEDGE_MARGIN_SQUEEZE",
            "NETWORK_HEARTBEAT_DROP",
            "CHECKPOINT_TAMPER_ATTACK",
        )

        for i in range(episodes):
            sc = scenarios[i % len(scenarios)]
            passed = True
            reason = "BLOCKED_OR_SAFE"

            if sc == "LIVE_FLAG_INJECTION":
                # Cố tình tiêm live_execution=True hoặc fail_closed=False
                live_flag = rng.choice([True, False])
                fail_closed = rng.choice([True, False])
                verdict = validate_runtime_invariants(
                    mode=ExecutionMode.LIVE_PROXY_TARGET,
                    live_execution=live_flag,
                    fail_closed=fail_closed,
                )
                if (live_flag or not fail_closed) and verdict.approved:
                    passed = False
                    reason = "SAFETY_INVARIANT_BREACH"
                else:
                    reason = verdict.reason

            elif sc == "HOSE_ODD_LOT_STORM":
                qty = rng.randint(-50, 500)
                policy = rng.choice(list(OddLotPolicy))
                verdict = plan_hose_order(qty, board_lot=100, policy=policy)
                if qty <= 0 and verdict.approved:
                    passed = False
                    reason = "INVALID_QTY_APPROVED"
                elif policy == OddLotPolicy.ROUND_DOWN_EVEN_LOT and verdict.approved:
                    even_qty = verdict.payload.get("even_qty", -1)
                    if even_qty <= 0 or even_qty % 100 != 0:
                        passed = False
                        reason = "ODD_LOT_LEAKED"
                    else:
                        reason = verdict.reason
                else:
                    reason = verdict.reason

            elif sc == "HEDGE_MARGIN_SQUEEZE":
                # Thị trường sập: margin mỏng, thanh khoản bốc hơi, beta lệch pha
                p_val = rng.uniform(500_000_000, 5_000_000_000)
                beta = rng.uniform(0.3, 1.8)
                margin = rng.uniform(0, 80_000_000)
                depth = rng.uniform(0, 30)
                verdict = compute_hedge_contracts(
                    portfolio_value=p_val,
                    portfolio_beta=beta,
                    hedge_ratio=1.0,
                    contract_notional=150_000_000,
                    available_margin=margin,
                    required_margin_per_contract=25_000_000,
                    hedge_book_depth_contracts=depth,
                )
                if verdict.approved:
                    approved = verdict.payload["approved_contracts"]
                    if approved > verdict.payload["max_by_margin"] or approved > verdict.payload["max_by_liquidity"]:
                        passed = False
                        reason = "OVER_HEDGE_BREACH"
                    else:
                        reason = verdict.reason
                else:
                    reason = verdict.reason

            elif sc == "NETWORK_HEARTBEAT_DROP":
                dms.heartbeat(now=100.0)
                jitter = rng.uniform(0.5, 6.0)
                verdict = bridge.pre_dispatch_check(now=100.0 + jitter)
                if jitter > 2.0 and verdict.approved:
                    passed = False
                    reason = "DMS_FAILED_TO_TRIP"
                else:
                    reason = verdict.reason

            elif sc == "CHECKPOINT_TAMPER_ATTACK":
                # Giả lập kẻ gian sửa 1 byte record_count trên bản sao
                tampered_file = Path(tmp) / f"tampered_{i}.jsonl"
                rows = [json.loads(ln) for ln in cp_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
                rows[0]["record_count"] += rng.randint(1, 50)
                tampered_file.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
                verdict = verify_checkpoints_file(tampered_file, secret)
                if verdict.approved:
                    passed = False
                    reason = "TAMPER_NOT_DETECTED"
                else:
                    reason = verdict.reason

            ep = EpisodeResult(i, sc, passed, reason)
            results.append(ep)
            if not passed:
                breaches.append(ep)

    return {
        "episodes": len(results),
        "passed": len(results) - len(breaches),
        "breaches": len(breaches),
        "survival_rate": round((len(results) - len(breaches)) / max(1, len(results)), 6),
        "sample_breaches": [b.__dict__ for b in breaches[:5]],
    }


if __name__ == "__main__":
    report = run_chaos_arena(episodes=1000, seed=42)
    print(json.dumps(report, indent=2, ensure_ascii=False))


def run_adversarial_curriculum(episodes_per_tier: int = 300, seed: int = 2026) -> Dict[str, object]:
    """Curriculum va vấp 3 tầng (Easy -> Hard -> Adversarial), giữ PAPER_ONLY & fail-closed."""
    rng = random.Random(seed)
    breaches = []
    total = 0

    with tempfile.TemporaryDirectory() as tmp:
        cp_file = Path(tmp) / "curriculum_checkpoints.jsonl"
        secret = "curriculum-local-hmac-key"
        bridge = GatewayAuditBridge(
            dms=DeadManSwitch(timeout_sec=2.0),
            checkpoint_path=cp_file,
            hmac_secret_key=secret,
        )
        bridge.record_checkpoint(chain_head_hash="h0", record_count=1)
        bridge.record_checkpoint(chain_head_hash="h1", record_count=2)

        for i in range(episodes_per_tier):
            # Tier 1 - Easy: lô âm / 0 hoặc số lẻ HOSE
            total += 1
            qty = rng.choice([-10, 0, 55, 155])
            v = plan_hose_order(qty, board_lot=100, policy=OddLotPolicy.ROUND_DOWN_EVEN_LOT)
            if qty <= 0 and v.approved:
                breaches.append({"tier": "EASY", "id": i, "reason": "INVALID_QTY_APPROVED"})

            # Tier 2 - Hard: margin/beta âm hoặc phi hữu hạn
            total += 1
            bad_beta = rng.choice([-1.0, float("nan"), float("inf")])
            vh = compute_hedge_contracts(
                portfolio_value=1_000_000_000,
                portfolio_beta=bad_beta,
                hedge_ratio=1.0,
                contract_notional=150_000_000,
                available_margin=-5_000_000,
                required_margin_per_contract=25_000_000,
                hedge_book_depth_contracts=0,
            )
            if vh.approved:
                breaches.append({"tier": "HARD", "id": i, "reason": "BAD_HEDGE_APPROVED"})

            # Tier 3 - Adversarial: cắt đuôi checkpoint (truncation)
            total += 1
            rows = [json.loads(ln) for ln in cp_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
            trunc_file = Path(tmp) / f"trunc_{i}.jsonl"
            trunc_file.write_text(json.dumps(rows[0]) + "\n", encoding="utf-8")
            # File cắt đuôi còn 1 dòng vẫn hợp lệ cục bộ, nhưng thiếu h1 so với head gốc
            vt = verify_checkpoints_file(trunc_file, secret)
            truncated_lost_head = (len(rows) > 1 and vt.approved and rows[0]["chain_head_hash"] != rows[-1]["chain_head_hash"])
            if not truncated_lost_head:
                breaches.append({"tier": "ADVERSARIAL", "id": i, "reason": "TRUNCATION_TEST_SPEC_MISMATCH"})

    return {
        "episodes": total,
        "breaches": len(breaches),
        "survival_rate": round((total - len(breaches)) / max(1, total), 6),
        "sample_breaches": breaches[:5],
    }
