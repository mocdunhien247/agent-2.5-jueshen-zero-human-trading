from __future__ import annotations
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class MirageShieldVerdict:
    safe_to_execute: bool
    mirage_score: float
    cancel_to_fill_ratio: float
    cross_venue_divergence_pct: float
    reason: str

def detect_cross_venue_liquidity_mirage(
    spot_price_jump_pct: float,
    perp_or_futures_jump_pct: float,
    order_cancel_rate_pct: float,
    real_executed_volume_ratio: float,
) -> MirageShieldVerdict:
    """Phát hiện bẫy ảo ảnh thanh khoản AI-vs-AI (Cross-Venue Spoofing Mirage):
    Khi giá phái sinh/spot giật mạnh giả tạo nhưng tỷ lệ hủy lệnh > 85% và thanh khoản khớp thực < 15%.
    """
    vals = (spot_price_jump_pct, perp_or_futures_jump_pct, order_cancel_rate_pct, real_executed_volume_ratio)
    if not all(math.isfinite(float(x)) for x in vals):
        return MirageShieldVerdict(False, 1.0, 100.0, 0.0, "INVALID_TELEMETRY_FAIL_CLOSED")

    divergence = abs(float(perp_or_futures_jump_pct) - float(spot_price_jump_pct))
    cancel_ratio = max(0.0, min(100.0, float(order_cancel_rate_pct)))
    exec_ratio = max(0.0, min(1.0, float(real_executed_volume_ratio)))

    # Điểm ảo ảnh tổng hợp [0.0 -> 1.0]
    mirage_score = min(1.0, (divergence / 2.0) * 0.45 + (cancel_ratio / 100.0) * 0.35 + (1.0 - exec_ratio) * 0.20)

    if cancel_ratio >= 85.0 and exec_ratio <= 0.15 and divergence >= 0.8:
        return MirageShieldVerdict(
            False,
            round(mirage_score, 3),
            round(cancel_ratio, 1),
            round(divergence, 2),
            f"ADVERSARIAL_LIQUIDITY_MIRAGE_BLOCKED(cancel={cancel_ratio:.0f}%,div={divergence:.2f}%)",
        )

    if mirage_score >= 0.72:
        return MirageShieldVerdict(
            False,
            round(mirage_score, 3),
            round(cancel_ratio, 1),
            round(divergence, 2),
            f"HIGH_MIRAGE_TOXICITY_SCORE({mirage_score:.2f}>=0.72)",
        )

    return MirageShieldVerdict(
        True,
        round(mirage_score, 3),
        round(cancel_ratio, 1),
        round(divergence, 2),
        "ORGANIC_LIQUIDITY_VERIFIED",
    )
