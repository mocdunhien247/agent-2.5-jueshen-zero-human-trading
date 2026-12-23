from __future__ import annotations

from dataclasses import dataclass

@dataclass(frozen=True)
class MXVContractSpec:
    symbol: str
    name_vi: str
    exchange: str
    tick_size: float
    multiplier_usd: float
    initial_margin_pct: float
    settlement: str = "T+0 Two-Way"

MXV_CONTRACTS: dict[str, MXVContractSpec] = {
    "CLE": MXVContractSpec("CLE", "Dầu thô WTI (Crude Oil)", "MXV / NYMEX", 0.01, 1000.0, 0.12),
    "SIE": MXVContractSpec("SIE", "Bạc (Silver)", "MXV / COMEX", 0.005, 5000.0, 0.14),
    "ZWA": MXVContractSpec("ZWA", "Lúa mì (Wheat)", "MXV / CBOT", 0.25, 50.0, 0.10),
}

def evaluate_mxv_margin_guard(
    symbol: str,
    price: float,
    contracts: int,
    account_equity_vnd: float,
    usd_vnd_rate: float = 25_400.0,
    stress_buffer: float = 1.25,
) -> dict[str, float | bool | str]:
    """Kiểm soát ký quỹ hàng hóa phái sinh MXV (áp dụng hệ số đệm 1.25x khi biến động mạnh)."""
    spec = MXV_CONTRACTS.get(symbol.upper(), MXV_CONTRACTS["CLE"])
    notional_vnd = abs(contracts) * price * spec.multiplier_usd * usd_vnd_rate
    required_im_vnd = notional_vnd * spec.initial_margin_pct * stress_buffer
    im_ratio = required_im_vnd / max(1.0, account_equity_vnd)
    return {
        "symbol": spec.symbol,
        "exchange": spec.exchange,
        "notional_vnd": round(notional_vnd, 2),
        "required_im_vnd": round(required_im_vnd, 2),
        "im_utilization_pct": round(im_ratio * 100.0, 2),
        "approved": im_ratio <= 0.80,
    }
