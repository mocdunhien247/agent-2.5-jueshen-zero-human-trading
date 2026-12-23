from __future__ import annotations

import concurrent.futures
import hashlib
import json
import random
import time
from datetime import datetime, timezone
from pathlib import Path

from src.market_physics.mxv_commodities import evaluate_mxv_margin_guard
from src.market_physics.realtime_adapter import fetch_binance_realtime_snapshot
from src.risk.hedge_engine import classify_regime, compute_basis, compute_ofi
from src.risk.replay_loader import load_stress_scenario

REGISTRY_PATH = Path("data/autolearn_registry.json")

def _sim_hose_t25_env(base_h: float, basis_sens: float) -> float:
    """Môi trường 1: Sập sàn HOSE T+2.5 mất thanh khoản."""
    rows = load_stress_scenario("data/stress_limit_down_t25.csv")
    if not rows:
        return -5.0
    net_pnl = 0.0
    for i in range(1, len(rows)):
        s0, s1 = float(rows[i - 1]["spot"]), float(rows[i]["spot"])
        f0, f1 = float(rows[i - 1]["future"]), float(rows[i]["future"])
        basis = (f1 - s1) / max(1.0, s1)
        ofi = float(rows[i]["bid_sz"]) - float(rows[i]["ask_sz"])
        active = float(rows[i]["drawdown"]) >= 0.04 or ofi < -800
        h_eff = max(0.0, min(1.0, base_h + basis_sens * basis)) if active else 0.0
        d_s = (s1 - s0) / max(1.0, s0)
        d_f = (f1 - f0) / max(1.0, f0)
        net_pnl += d_s - h_eff * d_f - (0.0005 * h_eff)
    return net_pnl * 100.0

def _sim_basis_blowout_env(base_h: float, basis_sens: float) -> float:
    """Môi trường 2: Lệch Basis phái sinh sâu (VN30F1M chiết khấu mạnh)."""
    rows = load_stress_scenario("data/stress_basis_blowout.csv")
    if not rows:
        return -3.0
    net_pnl = 0.0
    for i in range(1, len(rows)):
        s0, s1 = float(rows[i - 1]["spot"]), float(rows[i]["spot"])
        f0, f1 = float(rows[i - 1]["future"]), float(rows[i]["future"])
        basis = (f1 - s1) / max(1.0, s1)
        h_eff = max(0.0, min(1.0, base_h + basis_sens * basis))
        d_s = (s1 - s0) / max(1.0, s0)
        d_f = (f1 - f0) / max(1.0, f0)
        net_pnl += d_s - h_eff * d_f - (0.0005 * h_eff)
    return net_pnl * 100.0

def _sim_mxv_commodity_env(base_h: float, basis_sens: float) -> float:
    """Môi trường 3: Sốc giá Hàng hóa Phái sinh T+0 (MXV Dầu thô CLE)."""
    res = evaluate_mxv_margin_guard("CLE", price=74.5, contracts=2, account_equity_vnd=1_000_000_000.0)
    margin_penalty = 0.0 if res["approved"] else -2.5
    # Giả lập cú sốc giảm 6% giá dầu và phòng hộ đối ứng
    shock_ret = -0.06 + (base_h * 0.058) - (0.0006 * base_h) - (0.002 * abs(basis_sens - 1.5))
    return (shock_ret * 100.0) + margin_penalty

def _sim_live_crypto_env(base_h: float, basis_sens: float, symbol: str = "BTCUSDT") -> tuple[float, str]:
    """Môi trường 4: Dữ liệu sổ lệnh thật 24/7 (Domain Randomization Live Feed)."""
    try:
        snap, src = fetch_binance_realtime_snapshot(symbol)
        ofi = compute_ofi(snap)
        basis = compute_basis(snap)
        regime = classify_regime(snap, ofi, basis)
        h_eff = max(0.0, min(1.0, base_h + basis_sens * basis))
        # Điểm thưởng ổn định vi cấu trúc & kiểm soát chi phí thực thi
        micro_score = -(snap.drawdown * (1.0 - h_eff) * 100.0) - (0.04 * h_eff)
        return micro_score, f"{src} [{regime}]"
    except Exception:
        return -0.25, "LIVE_SANDBOX_FALLBACK"

def evaluate_across_all_environments(base_h: float, basis_sens: float) -> dict:
    """Chạy huấn luyện & chấm điểm song song trên cả 4 vũ trụ thị trường."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        f1 = pool.submit(_sim_hose_t25_env, base_h, basis_sens)
        f2 = pool.submit(_sim_basis_blowout_env, base_h, basis_sens)
        f3 = pool.submit(_sim_mxv_commodity_env, base_h, basis_sens)
        f4 = pool.submit(_sim_live_crypto_env, base_h, basis_sens, "BTCUSDT")

        s1 = f1.result()
        s2 = f2.result()
        s3 = f3.result()
        s4, live_tag = f4.result()

    # Điểm tổng hợp đa môi trường (trọng số ưu tiên bảo toàn vốn khi sập sàn & lệch basis)
    composite = (0.40 * s1) + (0.25 * s2) + (0.20 * s3) + (0.15 * s4)
    return {
        "composite_score": round(composite, 4),
        "env_scores": {
            "HOSE_T25": round(s1, 3),
            "VN30F_BASIS": round(s2, 3),
            "MXV_OIL": round(s3, 3),
            "LIVE_247": round(s4, 3),
        },
        "live_tag": live_tag,
        "base_h": round(base_h, 4),
        "basis_sens": round(basis_sens, 4),
    }

def run_multi_env_gym(generations: int = 10, delay_sec: float = 0.3) -> None:
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    if REGISTRY_PATH.exists():
        state = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    else:
        state = {}

    if "champion" not in state or "composite_score" not in state.get("champion", {}):
        base_eval = evaluate_across_all_environments(0.85, 1.50)
        state = {
            "architecture": "NVIDIA-Style Multi-Environment Parallel Gym (4 Worlds)",
            "containment": "PAPER_ONLY (live_execution = false)",
            "champion": base_eval,
            "generations_completed": 0,
            "history": [],
        }

    print(f"🚀 [JUESHEN MULTI-ENV GYM] Rèn luyện song song trên 4 vũ trụ thị trường ({generations} thế hệ)...")
    for _ in range(generations):
        champ = state["champion"]
        # Đột biến thông minh xung quanh nhà vô địch hiện tại
        cand_h = max(0.50, min(1.00, champ["base_h"] + random.uniform(-0.05, 0.05)))
        cand_sens = max(0.20, min(3.50, champ["basis_sens"] + random.uniform(-0.35, 0.35)))

        cand_eval = evaluate_across_all_environments(cand_h, cand_sens)
        promoted = cand_eval["composite_score"] > champ["composite_score"]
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

        badge = "🏆 THĂNG CẤP" if promoted else "🛡️ GIỮ NGUYÊN"
        print(
            f"  [Gen #{gen_num:02d}] Score={cand_eval['composite_score']:+.4f} "
            f"(HOSE:{cand_eval['env_scores']['HOSE_T25']:+.2f} | BASIS:{cand_eval['env_scores']['VN30F_BASIS']:+.2f} | "
            f"MXV:{cand_eval['env_scores']['MXV_OIL']:+.2f} | LIVE:{cand_eval['env_scores']['LIVE_247']:+.2f}) "
            f"-> {badge} [Best: {state['champion']['composite_score']:+.4f}]"
        )
        if delay_sec > 0:
            time.sleep(delay_sec)

if __name__ == "__main__":
    run_multi_env_gym(generations=10, delay_sec=0.2)
