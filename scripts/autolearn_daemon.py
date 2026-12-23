from __future__ import annotations

import hashlib
import json
import random
import time
from datetime import datetime, timezone
from pathlib import Path

from src.market_physics.realtime_adapter import fetch_binance_realtime_snapshot
from src.risk.hedge_engine import (
    classify_regime,
    compute_basis,
    compute_hedge_ratio,
    compute_ofi,
)
from src.risk.replay_loader import load_stress_scenario

REGISTRY_PATH = Path("data/autolearn_registry.json")

def _evaluate_candidate_policy(base_h: float, basis_sensitivity: float) -> dict[str, float]:
    """Chấm điểm bộ tham số trên kịch bản sập sàn T+2.5 (Stress-First Fitness)."""
    rows = load_stress_scenario("data/stress_limit_down_t25.csv")
    if not rows:
        return {"score": 0.0, "max_unhedged_loss": 1.0}

    net_pnl = 0.0
    for i, r in enumerate(rows):
        spot = float(r["spot"])
        fut = float(r["future"])
        basis = (fut - spot) / max(1.0, spot)
        ofi = float(r["bid_sz"]) - float(r["ask_sz"])
        regime = "S2" if float(r["drawdown"]) >= 0.05 or ofi < -1000 else "S0"
        h_raw = base_h + basis_sensitivity * basis
        h_eff = max(0.0, min(1.0, h_raw if regime in ("S1", "S2", "S3") else 0.0))

        if i > 0:
            prev_spot = float(rows[i - 1]["spot"])
            prev_fut = float(rows[i - 1]["future"])
            d_spot = (spot - prev_spot) / max(1.0, prev_spot)
            d_fut = (fut - prev_fut) / max(1.0, prev_fut)
            # Lợi nhuận danh mục có phòng hộ trừ chi phí giao dịch 0.05%
            step_ret = d_spot - h_eff * d_fut - (0.0005 * h_eff)
            net_pnl += step_ret

    return {"score": round(net_pnl * 100.0, 4), "base_h": round(base_h, 4), "basis_sens": round(basis_sensitivity, 4)}

def run_self_learning_cycles(cycles: int = 3, interval_sec: float = 1.5, symbol: str = "BTCUSDT") -> None:
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    if REGISTRY_PATH.exists():
        state = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    else:
        state = {
            "champion": {"base_h": 0.85, "basis_sens": 1.50, "score": -1.15},
            "generations_completed": 0,
            "history": [],
        }

    print(f"🧠 [JUESHEN AUTO-LEARN] Bắt đầu {cycles} chu kỳ tự học trên dữ liệu thật ({symbol}) | Chế độ: PAPER_ONLY")
    for c in range(1, cycles + 1):
        # 1. Quan sát thị trường thật 24/7
        try:
            snap, feed_src = fetch_binance_realtime_snapshot(symbol)
            ofi = compute_ofi(snap)
            basis = compute_basis(snap)
            regime = classify_regime(snap, ofi, basis)
        except Exception:
            feed_src = "OFFLINE_STRESS_SANDBOX"
            regime = "S2"
            basis = -0.015

        # 2. Đột biến tham số ứng viên trong giới hạn biên an toàn của con người
        champ = state["champion"]
        cand_h = max(0.50, min(1.00, champ["base_h"] + random.uniform(-0.04, 0.04)))
        cand_sens = max(0.50, min(3.00, champ["basis_sens"] + random.uniform(-0.25, 0.25)))

        # 3. Cổng kiểm duyệt Stress-First: Chỉ thăng cấp nếu tốt hơn Champion hiện tại
        eval_res = _evaluate_candidate_policy(cand_h, cand_sens)
        promoted = eval_res["score"] > champ["score"]
        if promoted:
            state["champion"] = eval_res

        state["generations_completed"] += 1
        record = {
            "gen": state["generations_completed"],
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "feed": feed_src,
            "live_regime": regime,
            "candidate": eval_res,
            "promoted": promoted,
            "champion_sha256": hashlib.sha256(json.dumps(state["champion"], sort_keys=True).encode()).hexdigest()[:16],
        }
        state["history"] = (state["history"] + [record])[-50:]
        REGISTRY_PATH.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")

        status_icon = "🚀 THĂNG CẤP" if promoted else "🛡️ GIỮ NGUYÊN"
        print(
            f"  [Gen #{record['gen']}] {feed_src} | Regime={regime} | "
            f"Candidate(h={cand_h:.3f}, score={eval_res['score']:+.4f}%) -> {status_icon} "
            f"(Champion score: {state['champion']['score']:+.4f}%)"
        )
        if c < cycles:
            time.sleep(interval_sec)

if __name__ == "__main__":
    run_self_learning_cycles(cycles=3, interval_sec=1.0, symbol="BTCUSDT")
