from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence


@dataclass(frozen=True)
class CandleBar:
    ts: str
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(frozen=True)
class BarSignal:
    index: int
    ts: str
    code: str
    strength: float
    bar_sha256: str


@dataclass(frozen=True)
class ScanReport:
    symbol: str
    bar_count: int
    dataset_sha256: str
    atr_wilder: float
    last_regime: str
    volatility_percentile_proxy: float
    volume_zscore_last: float
    anomalies: List[str]
    swing_highs: List[float]
    swing_lows: List[float]
    signals: List[BarSignal]


def _is_valid_bar(b: CandleBar) -> bool:
    vals = (b.open, b.high, b.low, b.close, b.volume)
    if not all(math.isfinite(v) for v in vals):
        return False
    if b.volume < 0 or b.low <= 0 or b.open <= 0 or b.close <= 0:
        return False
    if b.high < max(b.open, b.close, b.low) or b.low > min(b.open, b.close, b.high):
        return False
    return True


def compute_bar_hash(b: CandleBar) -> str:
    raw = json.dumps(
        {"ts": b.ts, "o": b.open, "h": b.high, "l": b.low, "c": b.close, "v": b.volume},
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def compute_dataset_hash(bars: Sequence[CandleBar]) -> str:
    chain = "GENESIS"
    for b in bars:
        payload = f"{chain}:{compute_bar_hash(b)}".encode("utf-8")
        chain = hashlib.sha256(payload).hexdigest()
    return chain


def scan_ohlcv_candles(
    symbol: str,
    bars: Sequence[CandleBar],
    *,
    atr_window: int = 14,
    volume_window: int = 20,
    strict_unique_ts: bool = True,
) -> ScanReport:
    """Quét OHLCV nâng cấp: Wilder ATR, swing points, volume z-score, hash chuỗi & kiểm tra dị thường."""
    if not bars:
        raise ValueError("EMPTY_OHLCV_BARS")
    if atr_window <= 0 or volume_window <= 0:
        raise ValueError("INVALID_SCAN_WINDOW")

    seen_ts = set()
    anomalies: List[str] = []
    signals: List[BarSignal] = []
    trs: List[float] = []
    spreads: List[float] = []

    wilder_atr: Optional[float] = None
    prev_close: Optional[float] = None

    for i, b in enumerate(bars):
        if not _is_valid_bar(b):
            raise ValueError(f"INVALID_OHLCV_BAR_AT_{i}")
        if strict_unique_ts:
            if b.ts in seen_ts:
                anomalies.append(f"DUPLICATE_TS:{b.ts}@{i}")
            seen_ts.add(b.ts)

        bar_hash = compute_bar_hash(b)
        tr = b.high - b.low if prev_close is None else max(
            b.high - b.low,
            abs(b.high - prev_close),
            abs(b.low - prev_close),
        )
        trs.append(tr)

        if wilder_atr is None:
            wilder_atr = tr
        else:
            alpha = 1.0 / min(i + 1, atr_window)
            wilder_atr = (wilder_atr * (1.0 - alpha)) + (tr * alpha)

        if prev_close is not None and prev_close > 0:
            gap_ratio = abs(b.open - prev_close) / prev_close
            if gap_ratio >= 0.03:
                anomalies.append(f"GAP_SPIKE:{b.ts}:{round(gap_ratio, 4)}")

        spread_ratio = (b.high - b.low) / max(b.close, 1e-9)
        spreads.append(spread_ratio)

        body = abs(b.close - b.open)
        upper_wick = b.high - max(b.open, b.close)
        lower_wick = min(b.open, b.close) - b.low

        if tr > 0:
            if body / tr < 0.15 and lower_wick > body * 2.0:
                signals.append(BarSignal(i, b.ts, "HAMMER_OR_PINBAR", round(lower_wick / tr, 3), bar_hash))
            elif body / tr > 0.75:
                code = "BULL_IMPULSE" if b.close > b.open else "BEAR_IMPULSE"
                signals.append(BarSignal(i, b.ts, code, round(body / tr, 3), bar_hash))
            if upper_wick > body * 2.5 and b.close < b.open:
                signals.append(BarSignal(i, b.ts, "SHOOTING_STAR_RISK", round(upper_wick / tr, 3), bar_hash))

        prev_close = b.close

    # Swing high / low đơn giản (cửa sổ 3 nến)
    swing_highs: List[float] = []
    swing_lows: List[float] = []
    for i in range(1, len(bars) - 1):
        if bars[i].high > bars[i - 1].high and bars[i].high >= bars[i + 1].high:
            swing_highs.append(bars[i].high)
        if bars[i].low < bars[i - 1].low and bars[i].low <= bars[i + 1].low:
            swing_lows.append(bars[i].low)

    # Volume z-score của nến cuối
    vols = [b.volume for b in bars[-volume_window:]]
    vol_mean = sum(vols) / len(vols)
    vol_var = sum((v - vol_mean) ** 2 for v in vols) / len(vols)
    vol_std = math.sqrt(vol_var)
    vol_z = 0.0 if vol_std == 0 else (bars[-1].volume - vol_mean) / vol_std
    if abs(vol_z) >= 2.5:
        anomalies.append(f"VOLUME_Z_EXTREME:{round(vol_z, 2)}")

    # Proxy phân vị biến động của nến cuối
    last_spread = spreads[-1]
    le_count = sum(1 for s in spreads if s <= last_spread)
    vol_pct = le_count / len(spreads)

    last = bars[-1]
    if last_spread >= 0.04 or abs(vol_z) >= 3.0:
        regime = "HIGH_VOL_EXPANSION"
    elif last.close >= last.open:
        regime = "TREND_UP_CONTROLLED"
    else:
        regime = "TREND_DOWN_OR_DEFENSIVE"

    return ScanReport(
        symbol=symbol,
        bar_count=len(bars),
        dataset_sha256=compute_dataset_hash(bars),
        atr_wilder=round(wilder_atr or 0.0, 6),
        last_regime=regime,
        volatility_percentile_proxy=round(vol_pct, 4),
        volume_zscore_last=round(vol_z, 4),
        anomalies=anomalies[-20:],
        swing_highs=swing_highs[-5:],
        swing_lows=swing_lows[-5:],
        signals=signals[-15:],
    )


def bars_from_rows(rows: Iterable[Dict[str, object]]) -> List[CandleBar]:
    return [
        CandleBar(
            ts=str(r["ts"]),
            open=float(r["open"]),
            high=float(r["high"]),
            low=float(r["low"]),
            close=float(r["close"]),
            volume=float(r.get("volume", 0.0)),
        )
        for r in rows
    ]
