from __future__ import annotations

from dataclasses import dataclass

SYMBOL_PRICE_FALLBACK: dict[str, float] = {
    "VN30/VN30F1M": 1320.50,
    "BTCUSDT": 96420.50,
    "ETHUSDT": 3420.00,
    "PAXGUSDT": 2650.00,
}

REGIME_BASE_GAUGES: dict[str, tuple[float, float, float]] = {
    "S0": (1.0, 0.0, 12.0),     # (limit_down_risk, hedge_ratio, margin_usage)
    "S2": (88.0, 70.0, 19.0),    # Stress T+2.5
}


@dataclass(frozen=True)
class StressScenarioRow:
    label: str
    shock_pct: float          # ví dụ -7.0
    hedge_ratio: float        # 0.0 .. 1.0
    hedge_efficiency: float   # 0.0 .. 1.0 (hiệu quả phòng hộ thực tế)
    unhedged_vnd: float
    hedged_vnd: float
    saved_vnd: float
    unhedged_pct: float
    hedged_pct: float


def normalize_symbol(symbol: str) -> str:
    return (symbol or "").strip().upper().replace(" ", "")


def resolve_symbol_price(symbol: str, live_price, last_good_price) -> float:
    key = normalize_symbol(symbol)
    for raw in (live_price, last_good_price):
        try:
            val = float(raw)
            if val > 0:
                # Chặn lỗi binding chéo: VN30 không thể mang giá crypto > 10_000
                if key == "VN30/VN30F1M" and val > 10000:
                    continue
                return val
        except (TypeError, ValueError):
            continue
    return SYMBOL_PRICE_FALLBACK.get(key, 0.0)


def resolve_card_status(regime: str, base_status: str) -> tuple[str, str]:
    """Đồng bộ trạng thái thẻ với regime toàn cục (fail-closed)."""
    reg = (regime or "S0").upper()
    if reg in ("S2", "S3", "STRESS"):
        return ("CHẶN MUA MỚI · PHÒNG HỘ", "danger")
    return (base_status or "AN TOÀN - CÓ THỂ MUA", "safe")


def build_stress_table(
    capital_vnd: float,
    hedge_ratio: float,
    hedge_efficiency: float = 0.65,
) -> list[StressScenarioRow]:
    """Tính toán nhất quán 100% giữa %, số tiền lỗ và phần giữ lại."""
    hr = max(0.0, min(1.0, float(hedge_ratio)))
    eff = max(0.0, min(1.0, float(hedge_efficiency)))
    cap = max(1.0, float(capital_vnd))

    scenarios = [
        ("Phiên giảm sàn T+2.5", -7.0),
        ("Basis giãn sâu", -3.6),
        ("3 phiên giảm liên tiếp", -5.2),
    ]

    rows: list[StressScenarioRow] = []
    for label, shock_pct in scenarios:
        unhedged_vnd = cap * (shock_pct / 100.0)
        # Nếu hr == 0 -> saved_vnd == 0.0 và hedged_vnd == unhedged_vnd (bắt buộc)
        saved_vnd = abs(unhedged_vnd) * hr * eff if hr > 0 else 0.0
        hedged_vnd = unhedged_vnd + saved_vnd

        rows.append(
            StressScenarioRow(
                label=label,
                shock_pct=shock_pct,
                hedge_ratio=hr,
                hedge_efficiency=eff,
                unhedged_vnd=unhedged_vnd,
                hedged_vnd=hedged_vnd,
                saved_vnd=saved_vnd,
                unhedged_pct=(unhedged_vnd / cap) * 100.0,
                hedged_pct=(hedged_vnd / cap) * 100.0,
            )
        )
    return rows


def format_toggle_label(current_regime: str) -> str:
    if (current_regime or "S0").upper() == "S0":
        return "Chế độ: S0 (Bình thường) → Chuyển sang S2 (Stress T+2.5)"
    return "Chế độ: S2 (Stress T+2.5) → Chuyển sang S0 (Bình thường)"
