from __future__ import annotations

import concurrent.futures
import hashlib
import json
import random
import time
from datetime import datetime, timezone
from pathlib import Path

from src.market_physics.mxv_commodities import evaluate_mxv_margin_guard
from src.risk.replay_loader import load_stress_scenario

REGISTRY_PATH = Path("data/autolearn_registry.json")

# 5 Mẫu phản ứng chuẩn của chuyên gia định lượng (Few-Shot Expert Demonstrations - GR00T 2 style)
EXPERT_DEMOS = [
    {"base_h": 0.85, "basis_sens": 1.50, "ofi_trigger": -900.0},
    {"base_h": 0.90, "basis_sens": 1.80, "ofi_trigger": -750.0},
    {"base_h": 0.88, "basis_sens": 2.10, "ofi_trigger": -850.0},
    {"base_h": 0.92, "basis_sens": 1.65, "ofi_trigger": -700.0},
    {"base_h": 0.87, "basis_sens": 1.95, "ofi_trigger": -800.0},
]

def _evaluate_randomized_universe(
    seed: int,
    base_h: float,
    basis_sens: float,
    ofi_trigger: float,
    hose_rows: list[dict],
    basis_rows: list[dict],
) -> float:
    """Chấm điểm ứng viên trong một vũ trụ thị trường bị nhiễu ngẫu nhiên (Domain Randomization)."""
    rng = random.Random(seed)
    slippage = rng.uniform(0.0003, 0.0015)      # Trượt giá ngẫu nhiên 0.03% - 0.15%
    shock_mult = rng.uniform(0.85, 1.35)        # Cường độ sập sàn biến thiên ±35%
    mxv_price = rng.uniform(62.0, 88.0)         # Giá dầu thô biến động ngẫu nhiên

    # 1. Vũ trụ HOSE T+2.5 biến thể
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

    # 2. Vũ trụ lệch Basis VN30F1M biến thể
    pnl_basis = 0.0
    for i in range(1, len(basis_rows)):
        s0, s1 = float(basis_rows[i - 1]["spot"]), float(basis_rows[i]["spot"])
        f0, f1 = float(basis_rows[i - 1]["future"]), float(basis_rows[i]["future"])
        basis = ((f1 - s1) / max(1.0, s1)) * shock_mult
        h_eff = max(0.0, min(1.0, base_h + basis_sens * basis))
        d_s = (s1 - s0) / max(1.0, s0)
        d_f = (f1 - f0) / max(1.0, f0)
        pnl_basis += d_s - h_eff * d_f - (slippage * h_eff)

    # 3. Vũ trụ hàng hóa phái sinh MXV biến thể
    mxv_check = evaluate_mxv_margin_guard("CLE", price=mxv_price, contracts=2, account_equity_vnd=1_000_000_000.0)
    mxv_pen = 0.0 if mxv_check["approved"] else -2.0
    pnl_mxv = (-0.055 * shock_mult + base_h * 0.052 * shock_mult - slippage * base_h) * 100.0 + mxv_pen

    return (0.45 * pnl_hose * 100.0) + (0.35 * pnl_basis * 100.0) + (0.20 * pnl_mxv)

def evaluate_100_worlds(base_h: float, basis_sens: float, ofi_trigger: float, num_worlds: int = 100) -> dict:
    """Rèn luyện song song trên 100 vũ trụ thị trường (Isaac Lab Parallel Gym)."""
    hose_rows = load_stress_scenario("data/stress_limit_down_t25.csv")
    basis_rows = load_stress_scenario("data/stress_basis_blowout.csv")

    scores = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        futures = [
            pool.submit(_evaluate_randomized_universe, w, base_h, basis_sens, ofi_trigger, hose_rows, basis_rows)
            for w in range(num_worlds)
        ]
        for f in futures:
            scores.append(f.result())

    avg_score = sum(scores) / len(scores)
    worst_5pct = sorted(scores)[max(0, int(0.05 * len(scores)))]
    # Điểm tổng hợp = Trung bình 100 vũ trụ + Trọng số chống sập đuôi trái (Worst 5% Tail)
    robust_fitness = (0.70 * avg_score) + (0.30 * worst_5pct)
    return {
        "robust_fitness": round(robust_fitness, 4),
        "avg_100_worlds": round(avg_score, 4),
        "worst_5pct_tail": round(worst_5pct, 4),
        "base_h": round(base_h, 4),
        "basis_sens": round(basis_sens, 4),
        "ofi_trigger": round(ofi_trigger, 1),
    }

def run_isaac_parallel_gym(generations: int = 8, delay_sec: float = 0.2) -> None:
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    state = json.loads(REGISTRY_PATH.read_text(encoding="utf-8")) if REGISTRY_PATH.exists() else {}

    if "champion" not in state or "robust_fitness" not in state.get("champion", {}):
        # Khởi tạo từ mẫu tốt nhất trong 5 Demo chuyên gia (5-Shot Imitation Warmup)
        demo_evals = [evaluate_100_worlds(d["base_h"], d["basis_sens"], d["ofi_trigger"]) for d in EXPERT_DEMOS]
        best_demo = max(demo_evals, key=lambda x: x["robust_fitness"])
        state = {
            "architecture": "Isaac-Lab 100-World Parallel Gym + 5-Shot Expert Imitation",
            "containment": "PAPER_ONLY (live_execution = false)",
            "champion": best_demo,
            "generations_completed": 0,
            "history": [],
        }

    print(f"🧠 [ISAAC-STYLE 100-WORLD GYM] Khởi động rèn luyện song song 100 vũ trụ ({generations} thế hệ)...")
    for _ in range(generations):
        champ = state["champion"]
        cand_h = max(0.55, min(1.00, champ["base_h"] + random.uniform(-0.04, 0.04)))
        cand_sens = max(0.30, min(3.50, champ["basis_sens"] + random.uniform(-0.30, 0.30)))
        cand_ofi = max(-1500.0, min(-300.0, champ["ofi_trigger"] + random.uniform(-120.0, 120.0)))

        cand_eval = evaluate_100_worlds(cand_h, cand_sens, cand_ofi, num_worlds=100)
        promoted = cand_eval["robust_fitness"] > champ["robust_fitness"]
        if promoted:
            state["champion"] = cand_eval

        state["generations_completed"] += 1
        gen_num = state["generations_completed"]
        champ_hash = hashlib.sha256(json.dumps(state["champion"], sort_keys=True).encode()).hexdigest()[:16]

        record = {
            "gen": gen_num,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "candidate": cand_eval,
            "promoted": promoted,
            "champion_sha256": champ_hash,
        }
        state["history"] = (state["history"] + [record])[-100:]
        REGISTRY_PATH.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")

        tag = "🏆 THĂNG CẤP" if promoted else "🛡️ GIỮ NGUYÊN"
        print(
            f"  [Gen #{gen_num:02d} · 100 Worlds] Fitness={cand_eval['robust_fitness']:+.4f} "
            f"(Avg100:{cand_eval['avg_100_worlds']:+.3f} | Tail5%:{cand_eval['worst_5pct_tail']:+.3f}) "
            f"-> {tag} [Best: {state['champion']['robust_fitness']:+.4f}]"
        )
        if delay_sec > 0:
            time.sleep(delay_sec)

if __name__ == "__main__":
    run_isaac_parallel_gym(generations=8, delay_sec=0.1)
