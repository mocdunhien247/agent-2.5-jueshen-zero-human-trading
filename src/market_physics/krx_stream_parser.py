from __future__ import annotations
import json
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class KrxTickSnapshot:
    symbol: str
    ceiling: float
    floor: float
    ref_price: float
    last_price: float
    volume: int
    feed_age_ms: float
    is_valid: bool
    reason: str

def parse_krx_websocket_frame(raw_frame: str | dict, feed_age_ms: float = 50.0, max_age_ms: float = 2000.0) -> KrxTickSnapshot:
    '''Giải mã thông điệp WebSocket KRX/SSI/DNSE (dạng chuỗi rút gọn '|' hoặc JSON) với kiểm tra fail-closed.'''
    age = float(feed_age_ms if feed_age_ms is not None else 999999.0)
    if not math.isfinite(age) or age < 0 or age > max_age_ms:
        return KrxTickSnapshot('UNKNOWN', 0.0, 0.0, 0.0, 0.0, 0, age, False, f'STALE_KRX_FEED({age:.0f}ms)')

    try:
        if isinstance(raw_frame, str):
            s = raw_frame.strip()
            if s.startswith('{'):
                d = json.loads(s)
            else:
                # Định dạng chuỗi rút gọn KRX: SYMBOL|CEILING|FLOOR|REF|LAST|VOLUME
                parts = [p.strip() for p in s.split('|')]
                if len(parts) < 6:
                    return KrxTickSnapshot('UNKNOWN', 0.0, 0.0, 0.0, 0.0, 0, age, False, 'MALFORMED_PIPE_FRAME')
                d = {
                    'symbol': parts[0],
                    'ceiling': float(parts[1]),
                    'floor': float(parts[2]),
                    'ref': float(parts[3]),
                    'last': float(parts[4]),
                    'volume': int(float(parts[5])),
                }
        elif isinstance(raw_frame, dict):
            d = raw_frame
        else:
            return KrxTickSnapshot('UNKNOWN', 0.0, 0.0, 0.0, 0.0, 0, age, False, 'UNSUPPORTED_FRAME_TYPE')

        sym = str(d.get('symbol') or '').strip().upper()
        ceil_px = float(d.get('ceiling') or d.get('ceil') or 0.0)
        floor_px = float(d.get('floor') or 0.0)
        ref_px = float(d.get('ref') or d.get('ref_price') or 0.0)
        last_px = float(d.get('last') or d.get('last_price') or d.get('match_price') or 0.0)
        vol = int(float(d.get('volume') or d.get('match_vol') or 0))

        if not sym or not all(math.isfinite(x) and x > 0 for x in (ceil_px, floor_px, ref_px, last_px)) or vol < 0:
            return KrxTickSnapshot(sym or 'UNKNOWN', ceil_px, floor_px, ref_px, last_px, max(0, vol), age, False, 'INVALID_NUMERIC_VALUES')

        if last_px < floor_px or last_px > ceil_px:
            return KrxTickSnapshot(sym, ceil_px, floor_px, ref_px, last_px, vol, age, False, f'HOSE_BAND_BREACH({last_px} not in [{floor_px},{ceil_px}])')

        return KrxTickSnapshot(sym, ceil_px, floor_px, ref_px, last_px, vol, age, True, 'KRX_TICK_OK')
    except Exception as exc:
        return KrxTickSnapshot('UNKNOWN', 0.0, 0.0, 0.0, 0.0, 0, age, False, f'PARSE_ERROR:{exc}')
