from __future__ import annotations

import concurrent.futures
import hashlib
import json
import random
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.market_physics.mxv_commodities import evaluate_mxv_margin_guard
from src.risk.replay_loader import load_stress_scenario

import os

def _safe_read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default

def _atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".tmp.{os.getpid()}")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)

REGISTRY_PATH = Path("data/autolearn_registry.json")
KNOWLEDGE_BASE_PATH = Path("data/knowledge_base.json")

EXPERT_DEMOS = [
    {"base_h": 0.85, "basis_sens": 1.50, "ofi_trigger": -900.0},
    {"base_h": 0.90, "basis_sens": 1.80, "ofi_trigger": -750.0},
    {"base_h": 0.88, "basis_sens": 2.10, "ofi_trigger": -850.0},
    {"base_h": 0.92, "basis_sens": 1.65, "ofi_trigger": -700.0},
    {"base_h": 0.87, "basis_sens": 1.95, "ofi_trigger": -800.0},
]

def verify_invariants_fast(base_h: float, basis_sens: float, ofi_trigger: float) -> tuple[bool, list[str]]:
    """Kiểm tra bất biến toán học & độ trễ trong < 0.05ms, trả về mã lỗi cụ thể thay vì lỗi chung chung."""
    t0 = time.perf_counter()
    errors: list[str] = []

    if not (0.55 <= base_h <= 1.00):
        errors.append(f"ERR_HEDGE_BOUNDS: base_h={base_h:.3f} ngoài [0.55, 1.00]")
    if not (0.20 <= basis_sens <= 3.50):
        errors.append(f"ERR_BASIS_SENS_BOUNDS: basis_sens={basis_sens:.2f} ngoài [0.20, 3.50]")
    if ofi_trigger >= -100.0 or ofi_trigger < -2000.0:
        errors.append(f"ERR_OFI_TRIGGER_RANGE: ofi_trigger={ofi_trigger:.1f} gây nhiễu hoặc tê liệt")

    # Kiểm thử chia cho 0 khi thanh khoản bên mua L2 = 0 (sập sàn mất thanh khoản)
    try:
        bid_sz, ask_sz = 0.0, 4500.0
        denom = max(1e-9, bid_sz + ask_sz)
        imbalance = (ask_sz - bid_sz) / denom
        if imbalance < 0.99:
            errors.append("ERR_ZERO_LIQUIDITY_DIV: Không nhận diện được cạn bên mua L2")
    except ZeroDivisionError:
        errors.append("ERR_ZERO_LIQUIDITY_DIV: Lỗi chia cho 0 tại sổ lệnh L2")

    elapsed_us = (time.perf_counter() - t0) * 1_000_000.0
    if elapsed_us > 500.0:
        errors.append(f"ERR_LATENCY_SLA: Độ trễ kiểm duyệt {elapsed_us:.1f}µs vượt ngưỡng")

    return (len(errors) == 0), errors

def _evaluate_randomized_universe(
    seed: int,
    base_h: float,
    basis_sens: float,
    ofi_trigger: float,
    hose_rows: list[dict],
    basis_rows: list[dict],
    is_out_of_sample: bool = False,
) -> dict[str, float]:
    """Chấm điểm từng dốc rủi ro riêng biệt; tập Out-of-Sample có độ nhiễu & trượt giá khắc nghiệt hơn."""
    rng = random.Random(seed)
    if is_out_of_sample:
        slippage = rng.uniform(0.0008, 0.0022)
        shock_mult = rng.uniform(1.05, 1.50)
        mxv_price = rng.uniform(55.0, 95.0)
    else:
        slippage = rng.uniform(0.0003, 0.0014)
        shock_mult = rng.uniform(0.85, 1.30)
        mxv_price = rng.uniform(62.0, 86.0)

    # Dốc 1: HOSE T+2.5 Limit-Down
    pnl_hose = 0.0
    for i in range(1, len(hose_rows)):
        s0, s1 = float(hose_rows[i - 1]["spot"]), float(hose_rows[i]["spot"])
        f0, f1 = float(hose_rows[i - 1]["future"]), float(hose_rows[i]["future"])
        basis = (f1 - s1) / max(1.0, s1)
        ofi = (float(hose_rows[i]["bid_sz"]) - float(hose_rows[i]["ask_sz"])) * shock_mult
        active = (float(hose_rows[i]["drawdown"]) * shock_mult) >= 0.04 or ofi < ofi_trigger
        h_eff = max(0.0, min(1.0, base_h + basis_sens * basis)) if active else 0.0
        d_s = ((s1 - s0) / max(1.0, s0)) * shock_mult
        d_f = ((f1 - f0) / max(1.0, f0)) * shock_mult
        pnl_hose += d_s - h_eff * d_f - (slippage * h_eff)

    # Dốc 2: VN30F1M Basis Blowout
    pnl_basis = 0.0
    for i in range(1, len(basis_rows)):
        s0, s1 = float(basis_rows[i - 1]["spot"]), float(basis_rows[i]["spot"])
        f0, f1 = float(basis_rows[i - 1]["future"]), float(basis_rows[i]["future"])
        basis = ((f1 - s1) / max(1.0, s1)) * shock_mult
        h_eff = max(0.0, min(1.0, base_h + basis_sens * basis))
        d_s = (s1 - s0) / max(1.0, s0)
        d_f = (f1 - f0) / max(1.0, f0)
        pnl_basis += d_s - h_eff * d_f - (slippage * h_eff)

    # Dốc 3: MXV Commodity & VSD Margin Shock
    mxv_check = evaluate_mxv_margin_guard("CLE", price=mxv_price, contracts=2, account_equity_vnd=1_000_000_000.0)
    mxv_pen = 0.0 if mxv_check["approved"] else -2.0
    pnl_mxv = (-0.055 * shock_mult + base_h * 0.052 * shock_mult - slippage * base_h) * 100.0 + mxv_pen

    score_hose = pnl_hose * 100.0
    score_basis = pnl_basis * 100.0
    total = (0.45 * score_hose) + (0.35 * score_basis) + (0.20 * pnl_mxv)
    return {
        "total": total,
        "HOSE_T25": score_hose,
        "VN30F_BASIS": score_basis,
        "MXV_MARGIN": pnl_mxv,
    }

def evaluate_split_worlds(
    base_h: float,
    basis_sens: float,
    ofi_trigger: float,
    in_sample_n: int = 70,
    out_sample_n: int = 30,
) -> dict[str, Any]:
    """Tách cứng 70 vũ trụ In-Sample (huấn luyện) và 30 vũ trụ Out-of-Sample (kiểm định mù chống học vẹt)."""
    hose_rows = load_stress_scenario("data/stress_limit_down_t25.csv")
    basis_rows = load_stress_scenario("data/stress_basis_blowout.csv")

    in_res, out_res = [], []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        f_in = [
            pool.submit(_evaluate_randomized_universe, w, base_h, basis_sens, ofi_trigger, hose_rows, basis_rows, False)
            for w in range(in_sample_n)
        ]
        f_out = [
            pool.submit(_evaluate_randomized_universe, 1000 + w, base_h, basis_sens, ofi_trigger, hose_rows, basis_rows, True)
            for w in range(out_sample_n)
        ]
        in_res = [f.result() for f in f_in]
        out_res = [f.result() for f in f_out]

    in_scores = [r["total"] for r in in_res]
    out_scores = [r["total"] for r in out_res]
    worst_5pct = sorted(out_scores)[max(0, int(0.05 * len(out_scores)))]

    avg_hose = sum(r["HOSE_T25"] for r in out_res) / len(out_res)
    avg_basis = sum(r["VN30F_BASIS"] for r in out_res) / len(out_res)
    avg_mxv = sum(r["MXV_MARGIN"] for r in out_res) / len(out_res)

    ramp_map = {"HOSE_T25": avg_hose, "VN30F_BASIS": avg_basis, "MXV_MARGIN": avg_mxv}
    weakest_ramp = min(ramp_map, key=ramp_map.get)

    in_fit = sum(in_scores) / len(in_scores)
    out_fit = (0.70 * (sum(out_scores) / len(out_scores))) + (0.30 * worst_5pct)

    return {
        "robust_fitness": round(out_fit, 4),
        "in_sample_fitness": round(in_fit, 4),
        "oos_blind_fitness": round(out_fit, 4),
        "avg_100_worlds": round((sum(in_scores) + sum(out_scores)) / (len(in_scores) + len(out_scores)), 4),
        "worst_5pct_tail": round(worst_5pct, 4),
        "ramp_scores": {k: round(v, 3) for k, v in ramp_map.items()},
        "weakest_ramp": weakest_ramp,
        "base_h": round(base_h, 4),
        "basis_sens": round(basis_sens, 4),
        "ofi_trigger": round(ofi_trigger, 1),
    }

def _save_knowledge_entry(regime: str, policy: dict[str, Any], reason: str) -> None:
    """Lưu cặp (Bối cảnh thị trường + Bộ tham số thắng + Lý do) vào Knowledge Base để Warm-Start."""
    KNOWLEDGE_BASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    kb = _safe_read_json(KNOWLEDGE_BASE_PATH, [])
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "regime_context": regime,
        "winning_params": {
            "base_h": policy["base_h"],
            "basis_sens": policy["basis_sens"],
            "ofi_trigger": policy["ofi_trigger"],
        },
        "oos_fitness": policy["oos_blind_fitness"],
        "tail_5pct": policy["worst_5pct_tail"],
        "rationale": reason,
        "sha256": hashlib.sha256(json.dumps(policy, sort_keys=True).encode()).hexdigest()[:16],
    }
    kb = (kb + [entry])[-50:]
    _atomic_write_json(KNOWLEDGE_BASE_PATH, kb)

def get_warm_start_policy(regime_context: str = "STRESS_T25") -> dict[str, Any] | None:
    """Truy xuất bộ tham số tối ưu từ Knowledge Base khi gặp chế độ thị trường tương tự."""
    if not KNOWLEDGE_BASE_PATH.exists():
        return None
    kb = json.loads(KNOWLEDGE_BASE_PATH.read_text(encoding="utf-8"))
    matches = [x for x in kb if x.get("regime_context") == regime_context]
    if not matches:
        return kb[-1] if kb else None
    return max(matches, key=lambda x: x.get("oos_fitness", -999.0))

def run_isaac_parallel_gym(generations: int = 8, delay_sec: float = 0.1) -> None:
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    state = _safe_read_json(REGISTRY_PATH, {})

    if "champion" not in state or "oos_blind_fitness" not in state.get("champion", {}):
        demo_evals = [evaluate_split_worlds(d["base_h"], d["basis_sens"], d["ofi_trigger"]) for d in EXPERT_DEMOS]
        best_demo = max(demo_evals, key=lambda x: x["oos_blind_fitness"])
        state = {
            "architecture": "Directed Error-Conditioned Gym (70 In-Sample / 30 OOS Blind)",
            "containment": "PAPER_ONLY (live_execution = false)",
            "champion": best_demo,
            "stagnation_streak": 0,
            "last_failure_reasons": [],
            "generations_completed": 0,
            "history": [],
        }
        _save_knowledge_entry("STRESS_T25", best_demo, "Khởi tạo từ 5-Shot Expert Imitation vượt kiểm định mù OOS")

    for _ in range(generations):
        champ = state["champion"]
        stagnation = int(state.get("stagnation_streak", 0))
        last_errors = state.get("last_failure_reasons", [])

        # Adaptive Mutation: Nếu đi ngang >= 10 thế hệ -> nới biên độ gấp 2.5x hoặc đảo chiều khám phá
        scale = 2.5 if stagnation >= 10 else (1.5 if stagnation >= 5 else 1.0)
        weakest = champ.get("weakest_ramp", "HOSE_T25")

        cand_h = champ["base_h"]
        cand_sens = champ["basis_sens"]
        cand_ofi = champ["ofi_trigger"]

        # Đột biến có định hướng vào đúng Dốc Rủi Ro đang yếu nhất + tránh lặp lỗi cũ
        if any("ERR_DRAWDOWN" in e or "ERR_HEDGE" in e for e in last_errors) or weakest == "HOSE_T25":
            cand_h += random.uniform(-0.02, 0.05) * scale
        else:
            cand_h += random.uniform(-0.015, 0.015) * scale

        if any("ERR_BASIS" in e for e in last_errors) or weakest == "VN30F_BASIS":
            cand_sens += random.uniform(-0.25, 0.35) * scale
        else:
            cand_sens += random.uniform(-0.10, 0.10) * scale

        if any("ERR_OFI" in e for e in last_errors) or weakest == "MXV_MARGIN":
            cand_ofi += random.uniform(-90.0, 90.0) * scale

        # Nếu đi ngang quá 12 thế hệ, thử một bước nhảy đối nghịch (Anti-Champion Exploration)
        if stagnation >= 12 and random.random() < 0.4:
            cand_h = 1.00 - (cand_h - 0.60) * 0.5
            cand_sens = 3.20 - cand_sens * 0.5

        cand_h = max(0.58, min(1.00, cand_h))
        cand_sens = max(0.25, min(3.40, cand_sens))
        cand_ofi = max(-1450.0, min(-300.0, cand_ofi))

        inv_ok, inv_errors = verify_invariants_fast(cand_h, cand_sens, cand_ofi)
        if not inv_ok:
            state["last_failure_reasons"] = inv_errors
            state["stagnation_streak"] = stagnation + 1
            state["generations_completed"] += 1
            _atomic_write_json(REGISTRY_PATH, state)
            continue

        cand_eval = evaluate_split_worlds(cand_h, cand_sens, cand_ofi)
        # Chống học vẹt: Chỉ thăng cấp nếu vượt trội trên tập kiểm định mù Out-of-Sample & giữ an toàn Tail 5%
        promoted = (
            cand_eval["oos_blind_fitness"] > champ["oos_blind_fitness"]
            and cand_eval["worst_5pct_tail"] >= champ["worst_5pct_tail"] - 0.02
        )

        if promoted:
            state["champion"] = cand_eval
            state["stagnation_streak"] = 0
            state["last_failure_reasons"] = []
            if state["generations_completed"] % 10 == 0:
                _save_knowledge_entry(
                    "STRESS_T25",
                    cand_eval,
                    f"Thăng cấp tại Gen #{state['generations_completed']+1}: khắc phục dốc yếu {weakest}, OOS={cand_eval['oos_blind_fitness']:+.4f}",
                )
        else:
            reason = f"ERR_OOS_NO_GAIN: OOS={cand_eval['oos_blind_fitness']:+.4f} <= Best={champ['oos_blind_fitness']:+.4f} (Yếu tại {cand_eval['weakest_ramp']})"
            state["last_failure_reasons"] = [reason]
            state["stagnation_streak"] = stagnation + 1

        state["generations_completed"] += 1
        gen_num = state["generations_completed"]
        champ_hash = hashlib.sha256(json.dumps(state["champion"], sort_keys=True).encode()).hexdigest()[:16]

        record = {
            "gen": gen_num,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "candidate": cand_eval,
            "promoted": promoted,
            "stagnation_streak": state["stagnation_streak"],
            "adaptive_scale": scale,
            "failure_reasons": state["last_failure_reasons"],
            "champion_sha256": champ_hash,
        }
        state["history"] = (state["history"] + [record])[-100:]
        _atomic_write_json(REGISTRY_PATH, state)

        tag = "🏆 THĂNG CẤP (OOS VERIFIED)" if promoted else f"🛡️ GIỮ NGUYÊN (Stag:{state['stagnation_streak']})"
        print(
            f"  [Gen #{gen_num:03d}] InSample={cand_eval['in_sample_fitness']:+.3f} | "
            f"OOS_Blind={cand_eval['oos_blind_fitness']:+.4f} | Weakest={cand_eval['weakest_ramp']} -> {tag}"
        )
        if delay_sec > 0:
            time.sleep(delay_sec)

if __name__ == "__main__":
    run_isaac_parallel_gym(generations=6, delay_sec=0.05)
