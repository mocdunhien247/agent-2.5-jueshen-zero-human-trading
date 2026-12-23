from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scripts.autolearn_daemon import (
    REGISTRY_PATH,
    _save_knowledge_entry,
    evaluate_split_worlds,
    get_warm_start_policy,
    verify_invariants_fast,
)

LEDGER_PATH = Path("data/controlled_healing_ledger.json")

HUMAN_SAFETY_BOUNDS = {
    "base_h": (0.60, 1.00),
    "basis_sens": (0.50, 3.00),
    "ofi_trigger": (-1400.0, -350.0),
    "min_tail_5pct": 0.25,
    "live_execution": False,
}

def _clamp(val: float, low: float, high: float) -> float:
    return max(low, min(high, val))

def ingest_knowledge_and_verify(
    knowledge_source: str,
    proposed_delta: dict[str, float] | None = None,
    regime_context: str = "STRESS_T25",
    use_warm_start: bool = True,
) -> dict[str, Any]:
    """
    Vòng lặp Nạp tri thức -> Kiểm định mù Out-of-Sample -> Tự sửa lỗi có định hướng -> Lưu Knowledge Base.
    """
    t0 = time.perf_counter()
    LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)

    reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8")) if REGISTRY_PATH.exists() else {"generations_completed": 0, "history": []}
    champion = reg.get("champion", {"base_h": 0.88, "basis_sens": 1.80, "ofi_trigger": -800.0})

    # Warm-start từ Knowledge Base nếu gặp bối cảnh thị trường tương tự
    anchor = dict(champion)
    warm_note = "Khởi điểm từ Champion hiện tại"
    if use_warm_start:
        kb_hit = get_warm_start_policy(regime_context)
        if kb_hit and kb_hit.get("oos_fitness", -999) >= champion.get("oos_blind_fitness", -999):
            wp = kb_hit["winning_params"]
            anchor.update(wp)
            warm_note = f"Warm-Start từ Knowledge Base ({regime_context}, SHA256:{kb_hit['sha256'][:8]})"

    baseline_eval = evaluate_split_worlds(anchor["base_h"], anchor["basis_sens"], anchor["ofi_trigger"])

    delta = proposed_delta or {"base_h": 0.01, "basis_sens": 0.08, "ofi_trigger": 20.0}
    cand_h = _clamp(anchor["base_h"] + delta.get("base_h", 0.0), *HUMAN_SAFETY_BOUNDS["base_h"])
    cand_sens = _clamp(anchor["basis_sens"] + delta.get("basis_sens", 0.0), *HUMAN_SAFETY_BOUNDS["basis_sens"])
    cand_ofi = _clamp(anchor["ofi_trigger"] + delta.get("ofi_trigger", 0.0), *HUMAN_SAFETY_BOUNDS["ofi_trigger"])

    # Bước 1: Kiểm tra bất biến toán học & tốc độ vi-giây
    inv_ok, inv_errors = verify_invariants_fast(cand_h, cand_sens, cand_ofi)
    cand_eval = evaluate_split_worlds(cand_h, cand_sens, cand_ofi)

    actions_taken: list[str] = [warm_note]
    final_policy = dict(cand_eval)
    status = "PROMOTED_OOS_VERIFIED"
    error_codes: list[str] = list(inv_errors)

    # Bước 2: Phân tích lỗi cụ thể & Sửa lỗi có kiểm soát (Error-Conditioned Self-Healing)
    if not inv_ok:
        final_policy = dict(baseline_eval)
        status = "ROLLBACK_INVARIANT_ERROR"
        actions_taken.append(f"Vi phạm bất biến: {'; '.join(inv_errors)} -> Khôi phục Champion.")
    elif cand_eval["worst_5pct_tail"] < HUMAN_SAFETY_BOUNDS["min_tail_5pct"]:
        err_msg = f"ERR_DRAWDOWN_TAIL5: Tail5%={cand_eval['worst_5pct_tail']:+.3f} < {HUMAN_SAFETY_BOUNDS['min_tail_5pct']} tại dốc {cand_eval['weakest_ramp']}"
        error_codes.append(err_msg)
        # Tự động sửa lỗi có định hướng: tăng phòng hộ cơ sở & điều chỉnh nhạy Basis
        repaired_h = _clamp(cand_h + 0.08, *HUMAN_SAFETY_BOUNDS["base_h"])
        repaired_sens = _clamp(cand_sens + 0.25, *HUMAN_SAFETY_BOUNDS["basis_sens"])
        repaired_eval = evaluate_split_worlds(repaired_h, repaired_sens, cand_ofi)
        if repaired_eval["worst_5pct_tail"] >= HUMAN_SAFETY_BOUNDS["min_tail_5pct"] and repaired_eval["oos_blind_fitness"] >= baseline_eval["oos_blind_fitness"]:
            final_policy = repaired_eval
            status = "SELF_HEALED_PROMOTED"
            actions_taken.append(f"Phát hiện {err_msg} -> Tự vá (base_h={repaired_h:.3f}, sens={repaired_sens:.2f}) vượt kiểm định OOS.")
        else:
            final_policy = dict(baseline_eval)
            status = "ROLLBACK_TAIL_RISK"
            actions_taken.append(f"{err_msg} -> Bản vá chưa đạt ngưỡng OOS, giữ nguyên Champion (Fail-Closed).")
    elif cand_eval["oos_blind_fitness"] <= baseline_eval["oos_blind_fitness"]:
        err_msg = f"ERR_OOS_REGRESSION: OOS={cand_eval['oos_blind_fitness']:+.4f} <= Baseline={baseline_eval['oos_blind_fitness']:+.4f} (Yếu tại {cand_eval['weakest_ramp']})"
        error_codes.append(err_msg)
        final_policy = dict(baseline_eval)
        status = "REJECTED_NO_OOS_GAIN"
        actions_taken.append(f"{err_msg} -> Truyền mã lỗi cho thế hệ đột biến tiếp theo.")
    else:
        actions_taken.append(
            f"Vượt kiểm định mù OOS ({baseline_eval['oos_blind_fitness']:+.4f} -> {cand_eval['oos_blind_fitness']:+.4f}) & lưu vào Knowledge Base."
        )

    # Cập nhật Registry & lưu Knowledge Base khi thăng cấp thành công
    if status in ("PROMOTED_OOS_VERIFIED", "SELF_HEALED_PROMOTED"):
        reg["champion"] = final_policy
        reg["stagnation_streak"] = 0
        reg["last_failure_reasons"] = []
        reg["generations_completed"] = int(reg.get("generations_completed", 0)) + 1
        REGISTRY_PATH.write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")
        _save_knowledge_entry(regime_context, final_policy, actions_taken[-1])
    else:
        reg["last_failure_reasons"] = error_codes
        REGISTRY_PATH.write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    record_core = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "knowledge_source": knowledge_source,
        "regime_context": regime_context,
        "status": status,
        "error_codes": error_codes,
        "baseline_fitness": baseline_eval["oos_blind_fitness"],
        "final_fitness": final_policy["oos_blind_fitness"],
        "weakest_ramp": final_policy.get("weakest_ramp", "HOSE_T25"),
        "actions": actions_taken,
        "latency_ms": elapsed_ms,
        "containment": "PAPER_ONLY (live_execution = false)",
    }
    record_core["audit_sha256"] = hashlib.sha256(json.dumps(record_core, sort_keys=True).encode("utf-8")).hexdigest()

    ledger = json.loads(LEDGER_PATH.read_text(encoding="utf-8")) if LEDGER_PATH.exists() else []
    ledger = (ledger + [record_core])[-100:]
    LEDGER_PATH.write_text(json.dumps(ledger, indent=2, ensure_ascii=False), encoding="utf-8")
    return record_core

if __name__ == "__main__":
    print("=== 1. Nạp tri thức tối ưu (Tập trung Dốc yếu nhất + Kiểm định mù OOS) ===")
    r1 = ingest_knowledge_and_verify("VN30F1M_OOS_CALIBRATION", {"base_h": 0.015, "basis_sens": 0.14, "ofi_trigger": 25.0})
    print(f"   Status: {r1['status']} | OOS: {r1['baseline_fitness']:+.4f} -> {r1['final_fitness']:+.4f} | Weakest: {r1['weakest_ramp']}")

    print("\n=== 2. Thử tri thức gây sập đuôi trái -> Tự chữa lành có định hướng ===")
    r2 = ingest_knowledge_and_verify("ADVERSARIAL_UNDERHEDGE_DRIFT", {"base_h": -0.25, "basis_sens": -0.80, "ofi_trigger": -200.0})
    print(f"   Status: {r2['status']} | Mã lỗi: {r2['error_codes']} | Hành động: {r2['actions'][-1]}")
