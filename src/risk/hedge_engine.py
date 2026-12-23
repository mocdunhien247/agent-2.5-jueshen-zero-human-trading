from __future__ import annotations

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


def compute_micro_price(snap: MicrostructureSnapshot) -> float:
    denom = snap.bid_sz + snap.ask_sz
    if denom <= 0:
        return 0.5 * (snap.bid_px + snap.ask_px)
    return (snap.ask_px * snap.bid_sz + snap.bid_px * snap.ask_sz) / denom


def compute_ofi(snap: MicrostructureSnapshot) -> float:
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
    if snap.spot <= 0:
        return 0.0
    return (snap.future - snap.spot) / snap.spot


def classify_regime(snap: MicrostructureSnapshot, ofi: float, basis: float) -> str:
    if snap.l2_stale_sec >= 5.0:
        return "S3"
    if snap.drawdown >= 0.12 or (ofi < -500 and basis < -0.025):
        return "S3"
    if snap.drawdown >= 0.05 or ofi < -200:
        return "S2"
    if snap.drawdown >= 0.02 or ofi < 0:
        return "S1"
    return "S0"


def compute_hedge_ratio(
    regime: str,
    basis: float,
    ofi: float,
    base_h: float = 0.85,
) -> float:
    if regime == "S0":
        return 0.0
    if regime == "S1":
        return max(0.0, min(1.0, base_h * 0.5))
    if regime == "S2":
        basis_adj = max(-0.15, min(0.25, basis * 5.0))
        ofi_adj = 0.05 if ofi < -300 else 0.0
        return max(0.0, min(1.25, base_h + basis_adj + ofi_adj))
    return 1.0


def vn30f_contracts(
    spot_value_vnd: float,
    hedge_ratio: float,
    vn30f_points: float,
    multiplier_vnd: float = 100_000.0,
) -> tuple[float, int]:
    denom = max(1.0, vn30f_points * multiplier_vnd)
    raw = (spot_value_vnd * hedge_ratio) / denom
    return raw, int(round(raw))
