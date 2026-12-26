from __future__ import annotations
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class ReflexAbsorptionPlan:
    execution_mode: str  # 'FULL_EXECUTION' | 'REFLEX_HAIRCUT_STEALTH' | 'HARD_VETO'
    adjusted_qty_ratio: float
    stealth_slice_count: int
    anti_hunting_jitter_ms: int
    reason: str

def compute_adversarial_reflex_plan(
    mirage_score: float,
    uncertainty_uq: float,
    active_mirage_cap: float = 0.72,
    active_uq_cap: float = 0.35,
) -> ReflexAbsorptionPlan:
    """Tính toán chiến thuật phản xạ chống săn thanh khoản (Anti-Liquidity-Hunting):
    - Vùng an toàn sạch: 100% quy mô.
    - Vùng nhiễu động đối kháng trung bình: tự động cắt giảm quy mô + chia nhỏ lệnh ngẫu nhiên hóa thời gian (Stealth Jitter).
    - Vùng độc hại cao: khóa cứng HARD_VETO.
    """
    m = float(mirage_score)
    u = float(uncertainty_uq)
    if not (math.isfinite(m) and math.isfinite(u)) or m >= active_mirage_cap or u > active_uq_cap:
        return ReflexAbsorptionPlan("HARD_VETO", 0.0, 0, 0, "TOXIC_REGIME_HARD_VETO")

    if m >= 0.42 or u >= (active_uq_cap * 0.75):
        # Cắt giảm quy mô tỷ lệ nghịch với điểm ảo ảnh & chia nhỏ thành 5-8 lát ẩn danh
        stress_factor = max(m / max(0.01, active_mirage_cap), u / max(0.01, active_uq_cap))
        ratio = round(max(0.25, min(0.75, 1.0 - 0.55 * stress_factor)), 2)
        slices = 6 if ratio <= 0.5 else 4
        jitter_ms = int(120 + stress_factor * 180)
        return ReflexAbsorptionPlan(
            "REFLEX_HAIRCUT_STEALTH",
            ratio,
            slices,
            jitter_ms,
            f"STEALTH_ABSORPTION_ACTIVE(ratio={ratio:.2f},slices={slices},jitter={jitter_ms}ms)",
        )

    return ReflexAbsorptionPlan("FULL_EXECUTION", 1.0, 1, 0, "CLEAN_LIQUIDITY_FULL_DISPATCH")
