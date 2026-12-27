from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional
from src.market_physics.global_exchange_registry import GLOBAL_EXCHANGES
from src.market_physics.global_session_clock import get_global_exchange_session

_EXCHANGE_ASSET_CLASS: dict[str, str] = {
    "VN_HOSE": "EQUITIES",
    "VN_HNX": "EQUITIES",
    "VN_UPCOM": "EQUITIES",
    "VN_DERIVATIVES": "DERIVATIVES",
    "VN_MXV_COMMODITIES": "COMMODITIES",
    "US_EQUITIES": "EQUITIES",
    "US_CME_FUTURES": "DERIVATIVES",
    "EU_XETRA_EURONEXT": "EQUITIES",
    "UK_LSE": "EQUITIES",
    "JP_TSE": "EQUITIES",
    "KR_KRX": "EQUITIES",
    "HK_HKEX": "EQUITIES",
    "SG_SGX": "EQUITIES",
    "IN_NSE": "EQUITIES",
    "AU_ASX": "EQUITIES",
    "CA_TSX": "EQUITIES",
    "TW_TWSE": "EQUITIES",
    "GLOBAL_FX_SPOT": "FOREX",
    "GLOBAL_CRYPTO_247": "CRYPTO",
}

@dataclass(frozen=True)
class StandardizedMarketPacket:
    valid: bool
    timestamp_utc: str
    exchange_code: str
    symbol: str
    asset_class: str
    market_session: str
    open_ret_pct: float
    high_ret_pct: float
    low_ret_pct: float
    close_ret_pct: float
    return_z_score: float
    llm_context_header: str
    reason: str

def standardize_cross_market_bar(
    exchange_code: str,
    symbol: str,
    bar_utc: datetime,
    open_px: float,
    high_px: float,
    low_px: float,
    close_px: float,
    prev_close_px: float,
    rolling_ret_std: float = 0.015,
) -> StandardizedMarketPacket:
    """
    Multi-Market Schema Standardizer (O(1), Scale-Invariant, Fail-Closed):
    1. Converts raw OHLC (90,000 USD BTC, 65,000 VND VNM, 1.08 EUR/USD) into relative % returns & Z-score.
    2. Aligns timestamp to strict UTC ISO-8601 and tags live market_session via GlobalSessionClock.
    3. Prepends deterministic asset_class context header for downstream AI/LLM models.
    """
    code = (exchange_code or "").strip().upper()
    sym = (symbol or "UNKNOWN").strip().upper()
    spec = GLOBAL_EXCHANGES.get(code)
    if spec is None:
        return StandardizedMarketPacket(
            False, "", code or "UNKNOWN", sym, "UNKNOWN", "CLOSED",
            0.0, 0.0, 0.0, 0.0, 0.0, "", f"UNSUPPORTED_EXCHANGE({code})"
        )

    prices = (open_px, high_px, low_px, close_px, prev_close_px, rolling_ret_std)
    if any(not math.isfinite(float(x)) or float(x) <= 0.0 for x in prices) or high_px < low_px:
        return StandardizedMarketPacket(
            False, "", code, sym, _EXCHANGE_ASSET_CLASS.get(code, "EQUITIES"), "CLOSED",
            0.0, 0.0, 0.0, 0.0, 0.0, "", "INVALID_OHLC_OR_PREV_CLOSE_FAIL_CLOSED"
        )

    utc_dt = bar_utc.astimezone(timezone.utc) if bar_utc.tzinfo is not None else bar_utc.replace(tzinfo=timezone.utc)
    ts_iso = utc_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    sess = get_global_exchange_session(code, utc_dt)
    asset_cls = _EXCHANGE_ASSET_CLASS.get(code, "EQUITIES")

    open_ret = ((open_px - prev_close_px) / prev_close_px) * 100.0
    high_ret = ((high_px - prev_close_px) / prev_close_px) * 100.0
    low_ret = ((low_px - prev_close_px) / prev_close_px) * 100.0
    close_ret = ((close_px - prev_close_px) / prev_close_px) * 100.0
    z_score = (close_ret / 100.0) / max(1e-6, rolling_ret_std)

    header = (
        f"[ASSET_CLASS={asset_cls} | VENUE={code} | SYMBOL={sym} | "
        f"SETTLEMENT={spec.settlement_cycle} | SESSION={sess.phase} | UTC={ts_iso}]"
    )
    return StandardizedMarketPacket(
        valid=True,
        timestamp_utc=ts_iso,
        exchange_code=code,
        symbol=sym,
        asset_class=asset_cls,
        market_session=sess.phase,
        open_ret_pct=round(open_ret, 4),
        high_ret_pct=round(high_ret, 4),
        low_ret_pct=round(low_ret, 4),
        close_ret_pct=round(close_ret, 4),
        return_z_score=round(z_score, 4),
        llm_context_header=header,
        reason="SCHEMA_STANDARDIZED_SCALE_INVARIANT",
    )
