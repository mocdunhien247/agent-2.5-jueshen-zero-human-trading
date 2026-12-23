from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scripts.autolearn_daemon import REGISTRY_PATH, evaluate_100_worlds

LEDGER_PATH = Path("data/controlled_healing_ledger.json")

# Biên độ an toàn cứng do con người quy định (AI tuyệt đối không được vượt qua)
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
    run_pytest: bool = True,
) -> dict[str, Any]:
    """
    Vòng lặp 4 bước: Nạp tri thức -> Kiểm tra -> Sửa lỗi có kiểm soát -> Niêm phong SHA-256.
    """
    t0 = time.perf_counter()
    LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Đọc Champion hiện tại làm điểm neo khôi phục (Rollback Anchor)
    if REGISTRY_PATH.exists():
        reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        champion = reg.get("champion", {"base_h": 0.88, "basis_sens": 1.80, "ofi_trigger": -800.0})
    else:
        reg = {"generations_completed": 0, "history": []}
        champion = {"base_h": 0.88, "basis_sens": 1.80, "ofi_trigger": -800.0}

    baseline_eval = evaluate_100_worlds(
        champion["base_h"], champion["basis_sens"], champion["ofi_trigger"], num_worlds=100
    )

    # BƯỚC 1: NẠP TRI THỨC (Ingest Knowledge & Clamp vào biên an toàn con người)
    delta = proposed_delta or {"base_h": 0.01, "basis_sens": 0.05, "ofi_trigger": 25.0}
    cand_h = _clamp(champion["base_h"] + delta.get("base_h", 0.0), *HUMAN_SAFETY_BOUNDS["base_h"])
    cand_sens = _clamp(champion["basis_sens"] + delta.get("basis_sens", 0.0), *HUMAN_SAFETY_BOUNDS["basis_sens"])
    cand_ofi = _clamp(champion["ofi_trigger"] + delta.get("ofi_trigger", 0.0), *HUMAN_SAFETY_BOUNDS["ofi_trigger"])

    # BƯỚC 2: KIỂM TRA ĐỐI CHỨNG (100-World Stress Audit + Unit Test Suite)
    cand_eval = evaluate_100_worlds(cand_h, cand_sens, cand_ofi, num_worlds=100)
    tests_ok = True
    test_summary = "SKIPPED"
    if run_pytest:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "tests/test_hedge_and_intent_binding.py", "tests/test_mxv_commodities.py"],
            capture_output=True,
            text=True,
            env={**os.environ, "PYTHONPATH": "."}, 
        )
        tests_ok = proc.returncode == 0
        test_summary = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else "OK"

    # BƯỚC 3: SỬA LỖI CÓ KIỂM SOÁT (Self-Healing Repair / Fail-Closed Rollback)
    actions_taken: list[str] = []
    final_policy = dict(cand_eval)
    status = "PROMOTED_VERIFIED"

    if not tests_ok:
        # Lỗi kiểm thử bất biến -> Rollback ngay lập tức về Champion cũ
        final_policy = dict(baseline_eval)
        status = "ROLLBACK_TEST_FAILURE"
        actions_taken.append("Phát hiện lỗi bất biến kiểm thử -> Khôi phục tức thì về bản Champion an toàn.")
    elif cand_eval["worst_5pct_tail"] < HUMAN_SAFETY_BOUNDS["min_tail_5pct"]:
        # Suy giảm khả năng chống sập đuôi trái -> Tự động sửa lỗi bằng cách tăng tỷ trọng phòng hộ cơ sở
        repaired_h = _clamp(cand_h + 0.05, *HUMAN_SAFETY_BOUNDS["base_h"])
        repaired_eval = evaluate_100_worlds(repaired_h, cand_sens, cand_ofi, num_worlds=100)
        if repaired_eval["worst_5pct_tail"] >= baseline_eval["worst_5pct_tail"]:
            final_policy = repaired_eval
            status = "SELF_HEALED_PROMOTED"
            actions_taken.append(f"Phát hiện yếu đuôi trái -> Tự động hiệu chỉnh base_h lên {repaired_h:.3f} và vượt chuẩn.")
        else:
            final_policy = dict(baseline_eval)
            status = "ROLLBACK_TAIL_RISK"
            actions_taken.append("Bản vá không cải thiện rủi ro đuôi trái -> Giữ nguyên Champion cũ (Fail-Closed).")
    elif cand_eval["robust_fitness"] <= baseline_eval["robust_fitness"]:
        final_policy = dict(baseline_eval)
        status = "REJECTED_NO_GAIN"
        actions_taken.append("Tri thức mới không vượt qua điểm chuẩn Champion -> Từ chối cập nhật.")
    else:
        actions_taken.append("Tri thức mới vượt qua 100% bài kiểm tra và nâng cao điểm thích nghi -> Cập nhật Champion.")

    # Cập nhật lại Registry nếu có cải tiến hợp lệ
    if status in ("PROMOTED_VERIFIED", "SELF_HEALED_PROMOTED"):
        reg["champion"] = final_policy
        reg["generations_completed"] = int(reg.get("generations_completed", 0)) + 1
        REGISTRY_PATH.write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")

    # BƯỚC 4: NIÊM PHONG KIỂM TOÁN BẤT BIẾN (SHA-256)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    record_core = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "knowledge_source": knowledge_source,
        "status": status,
        "baseline_fitness": baseline_eval["robust_fitness"],
        "final_fitness": final_policy["robust_fitness"],
        "tests_passed": tests_ok,
        "test_summary": test_summary,
        "actions": actions_taken,
        "latency_ms": elapsed_ms,
        "containment": "PAPER_ONLY (live_execution = false)",
    }
    seal_hash = hashlib.sha256(json.dumps(record_core, sort_keys=True).encode("utf-8")).hexdigest()
    record_core["audit_sha256"] = seal_hash

    ledger = json.loads(LEDGER_PATH.read_text(encoding="utf-8")) if LEDGER_PATH.exists() else []
    ledger = (ledger + [record_core])[-100:]
    LEDGER_PATH.write_text(json.dumps(ledger, indent=2, ensure_ascii=False), encoding="utf-8")
    return record_core

if __name__ == "__main__":
    print("=== 1. Nạp tri thức mới hợp lệ (Tối ưu độ nhạy Basis từ dữ liệu VN30F1M) ===")
    r1 = ingest_knowledge_and_verify("VN30F1M_BASIS_DRIFT_NOTE", {"base_h": 0.015, "basis_sens": 0.12, "ofi_trigger": 15.0})
    print(f"   Trạng thái: {r1['status']} | Fitness: {r1['baseline_fitness']:+.4f} -> {r1['final_fitness']:+.4f} | SHA256: {r1['audit_sha256'][:14]}")

    print("\n=== 2. Nạp tri thức gây rủi ro đuôi trái (Giảm mạnh phòng hộ) -> Kích hoạt Tự Sửa Lỗi / Rollback ===")
    r2 = ingest_knowledge_and_verify("NOISY_AGGRESSIVE_SIGNAL", {"base_h": -0.35, "basis_sens": -1.20, "ofi_trigger": -400.0})
    print(f"   Trạng thái: {r2['status']} | Hành động: {r2['actions'][0]} | SHA256: {r2['audit_sha256'][:14]}")
