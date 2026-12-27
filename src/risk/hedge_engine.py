from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class MicrostructureSnapshot:
    spot: float
    future: float
    bid_px: float
    ask_px: float
    bid_sz: float
    ask_sz: float
    prev_bid_px: float
    prev_bid_sz: float
    prev_ask_px: float
    prev_ask_sz: float
    drawdown: float
    l2_stale_sec: float = 0.0


def _is_valid_finite(*vals: float) -> bool:
    return all(math.isfinite(v) for v in vals)


class AdaptiveVolatilityTracker:
    """EWMA volatility estimator for intraday micro-price regime adaptation."""

    def __init__(self, alpha: float = 0.2, baseline_vol: float = 0.005):
        self.alpha = max(0.01, min(0.99, alpha))
        self.baseline_vol = max(1e-6, baseline_vol)
        self._last_price: float | None = None
        self._ewma_var: float = baseline_vol ** 2

    def update(self, price: float) -> float:
        if not math.isfinite(price) or price <= 0.0:
            return math.sqrt(self._ewma_var)
        if self._last_price is not None and self._last_price > 0.0:
            ret = (price - self._last_price) / self._last_price
            self._ewma_var = self.alpha * (ret * ret) + (1.0 - self.alpha) * self._ewma_var
        self._last_price = price
        return math.sqrt(self._ewma_var)

    @property
    def vol_ratio(self) -> float:
        return math.sqrt(self._ewma_var) / self.baseline_vol


def compute_micro_price(snap: MicrostructureSnapshot) -> float:
    if not _is_valid_finite(snap.bid_px, snap.ask_px, snap.bid_sz, snap.ask_sz):
        return 0.0
    denom = snap.bid_sz + snap.ask_sz
    if denom <= 0:
        return 0.5 * (snap.bid_px + snap.ask_px)
    return (snap.ask_px * snap.bid_sz + snap.bid_px * snap.ask_sz) / denom


def compute_ofi(snap: MicrostructureSnapshot) -> float:
    if not _is_valid_finite(
        snap.bid_px, snap.prev_bid_px, snap.bid_sz, snap.prev_bid_sz,
        snap.ask_px, snap.prev_ask_px, snap.ask_sz, snap.prev_ask_sz,
    ):
        return -1e9

    if snap.bid_px > snap.prev_bid_px:
        delta_bid = snap.bid_sz
    elif snap.bid_px == snap.prev_bid_px:
        delta_bid = snap.bid_sz - snap.prev_bid_sz
    else:
        delta_bid = -snap.prev_bid_sz

    if snap.ask_px < snap.prev_ask_px:
        delta_ask = snap.ask_sz
    elif snap.ask_px == snap.prev_ask_px:
        delta_ask = snap.ask_sz - snap.prev_ask_sz
    else:
        delta_ask = -snap.prev_ask_sz

    return delta_bid - delta_ask


def compute_basis(snap: MicrostructureSnapshot) -> float:
    if not _is_valid_finite(snap.spot, snap.future) or snap.spot <= 0:
        return 0.0
    return (snap.future - snap.spot) / snap.spot


def compute_liquidity_stress(snap: MicrostructureSnapshot) -> float:
    """Returns [0.0, 1.0] stress score measuring bid-side liquidity evaporation."""
    if not _is_valid_finite(snap.bid_sz, snap.ask_sz, snap.prev_bid_sz):
        return 1.0
    total_depth = snap.bid_sz + snap.ask_sz
    if total_depth <= 0.0:
        return 1.0
    imbalance = max(0.0, (snap.ask_sz - snap.bid_sz) / total_depth)
    bid_drop = 0.0
    if snap.prev_bid_sz > 0.0 and snap.bid_sz < snap.prev_bid_sz:
        bid_drop = (snap.prev_bid_sz - snap.bid_sz) / snap.prev_bid_sz
    return max(0.0, min(1.0, 0.6 * imbalance + 0.4 * bid_drop))


def classify_regime(
    snap: MicrostructureSnapshot,
    ofi: float,
    basis: float,
    ewma_vol: float | None = None,
    baseline_vol: float = 0.005,
) -> str:
    if not _is_valid_finite(snap.spot, snap.future, snap.drawdown, snap.l2_stale_sec, ofi, basis):
        return "S3"
    if snap.spot <= 0.0 or snap.future <= 0.0 or snap.l2_stale_sec >= 5.0:
        return "S3"

    vol_mult = 1.0
    if ewma_vol is not None and math.isfinite(ewma_vol) and baseline_vol > 0.0:
        vol_mult = max(0.75, min(1.5, ewma_vol / baseline_vol))

    s3_dd = 0.12 / vol_mult
    s2_dd = 0.05 / vol_mult
    s1_dd = 0.02 / vol_mult

    liq_stress = compute_liquidity_stress(snap)

    if snap.drawdown >= s3_dd or (ofi < -500 and basis < -0.025) or (liq_stress >= 0.90 and basis < -0.02):
        return "S3"
    if snap.drawdown >= s2_dd or ofi < -200 or liq_stress >= 0.75:
        return "S2"
    if snap.drawdown >= s1_dd or ofi < 0 or liq_stress >= 0.55:
        return "S1"
    return "S0"


def compute_hedge_ratio(
    regime: str,
    basis: float,
    ofi: float,
    base_h: float = 0.85,
    ewma_vol: float = 0.0,
    liquidity_stress: float = 0.0,
) -> float:
    if not _is_valid_finite(basis, ofi, base_h, ewma_vol, liquidity_stress):
        return 1.0
    if regime == "S0":
        return 0.0
    if regime == "S1":
        vol_boost = max(0.0, min(0.15, (ewma_vol - 0.005) * 10.0)) if ewma_vol > 0.005 else 0.0
        return max(0.0, min(1.0, base_h * 0.5 + vol_boost))
    if regime == "S2":
        basis_adj = max(-0.15, min(0.25, basis * 5.0))
        ofi_adj = 0.05 if ofi < -300 else 0.0
        stress_adj = 0.10 * max(0.0, min(1.0, liquidity_stress))
        return max(0.0, min(1.25, base_h + basis_adj + ofi_adj + stress_adj))
    return 1.0


def vn30f_contracts(
    spot_value_vnd: float,
    hedge_ratio: float,
    vn30f_points: float,
    multiplier_vnd: float = 100_000.0,
) -> tuple[float, int]:
    if not _is_valid_finite(spot_value_vnd, hedge_ratio, vn30f_points, multiplier_vnd):
        return 0.0, 0
    denom = max(1.0, vn30f_points * multiplier_vnd)
    raw = (spot_value_vnd * hedge_ratio) / denom
    return raw, int(round(raw))
