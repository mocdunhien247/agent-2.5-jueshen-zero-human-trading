from __future__ import annotations
import math
from dataclasses import dataclass

# Tỷ giá quy đổi tham chiếu về 1 USD (1 USD = X đơn vị tiền tệ bản địa)
DEFAULT_FX_PER_USD: dict[str, float] = {
    "USD": 1.0,
    "VND": 25450.0,
    "EUR": 0.92,
    "JPY": 156.5,
    "HKD": 7.78,
    "GBP": 0.79,
    "KRW": 1380.0,
    "SGD": 1.34,
    "INR": 84.5,
    "AUD": 1.54,
    "CAD": 1.39,
    "TWD": 32.5,
    "GBP": 0.79,
    "KRW": 1380.0,
    "SGD": 1.34,
    "INR": 84.5,
    "AUD": 1.54,
    "CAD": 1.39,
    "TWD": 32.5,
}

EXCHANGE_NATIVE_CURRENCY: dict[str, str] = {
    "VN_HOSE": "VND",
    "US_EQUITIES": "USD",
    "US_CME_FUTURES": "USD",
    "EU_XETRA_EURONEXT": "EUR",
    "JP_TSE": "JPY",
    "HK_HKEX": "HKD",
    "GLOBAL_CRYPTO_247": "USD",
    "VN_HNX": "VND",
    "VN_UPCOM": "VND",
    "UK_LSE": "GBP",
    "KR_KRX": "KRW",
    "SG_SGX": "SGD",
    "GLOBAL_FX_SPOT": "USD",
    "VN_DERIVATIVES": "VND",
    "VN_MXV_COMMODITIES": "VND",
    "IN_NSE": "INR",
    "AU_ASX": "AUD",
    "CA_TSX": "CAD",
    "TW_TWSE": "TWD",
    "VN_HNX": "VND",
    "VN_UPCOM": "VND",
    "UK_LSE": "GBP",
    "KR_KRX": "KRW",
    "SG_SGX": "SGD",
    "GLOBAL_FX_SPOT": "USD",
    "VN_DERIVATIVES": "VND",
    "VN_MXV_COMMODITIES": "VND",
    "IN_NSE": "INR",
    "AU_ASX": "AUD",
    "CA_TSX": "CAD",
    "TW_TWSE": "TWD",
}

@dataclass(frozen=True)
class GlobalFxRiskVerdict:
    approved: bool
    native_currency: str
    native_notional: float
    order_usd_equiv: float
    projected_total_usd: float
    portfolio_utilization_pct: float
    reason: str

def evaluate_global_fx_portfolio_exposure(
    exchange_code: str,
    native_notional: float,
    current_global_exposure_usd: float,
    total_nav_usd: float,
    max_global_utilization_pct: float = 80.0,
    fx_rates_per_usd: dict[str, float] | None = None,
) -> GlobalFxRiskVerdict:
    """Quy đổi lệnh đa tiền tệ (VND, USD, EUR, JPY, HKD) về USD NAV và khóa trần rủi ro toàn cầu."""
    code = (exchange_code or "").strip().upper()
    rates = fx_rates_per_usd or DEFAULT_FX_PER_USD
    ccy = EXCHANGE_NATIVE_CURRENCY.get(code, "USD")
    rate = float(rates.get(ccy, 0.0))

    vals = (native_notional, current_global_exposure_usd, total_nav_usd, max_global_utilization_pct, rate)
    if not all(math.isfinite(float(x)) for x in vals) or native_notional <= 0 or total_nav_usd <= 0 or rate <= 0:
        return GlobalFxRiskVerdict(False, ccy, float(native_notional), 0.0, 0.0, 0.0, "INVALID_FX_OR_NAV_INPUT")

    order_usd = float(native_notional) / rate
    projected_usd = max(0.0, float(current_global_exposure_usd)) + order_usd
    util_pct = (projected_usd / float(total_nav_usd)) * 100.0

    if util_pct > max_global_utilization_pct + 1e-6:
        return GlobalFxRiskVerdict(
            False, ccy, round(native_notional, 2), round(order_usd, 2),
            round(projected_usd, 2), round(util_pct, 2),
            f"GLOBAL_NAV_CAP_EXCEEDED({util_pct:.1f}% > {max_global_utilization_pct:.1f}%)"
        )

    return GlobalFxRiskVerdict(
        True, ccy, round(native_notional, 2), round(order_usd, 2),
        round(projected_usd, 2), round(util_pct, 2),
        f"GLOBAL_FX_COMPLIANT({ccy}->USD)"
    )
