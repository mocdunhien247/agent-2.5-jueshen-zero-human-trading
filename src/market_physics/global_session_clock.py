from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

@dataclass(frozen=True)
class GlobalSessionStatus:
    exchange_code: str
    local_time_str: str
    timezone_name: str
    phase: str
    allow_new_orders: bool
    note: str

_EXCHANGE_TZ = {
    "VN_HOSE": "Asia/Ho_Chi_Minh",
    "VN_HNX": "Asia/Ho_Chi_Minh",
    "VN_UPCOM": "Asia/Ho_Chi_Minh",
    "VN_DERIVATIVES": "Asia/Ho_Chi_Minh",
    "VN_MXV_COMMODITIES": "Asia/Ho_Chi_Minh",
    "US_EQUITIES": "America/New_York",
    "US_CME_FUTURES": "America/Chicago",
    "EU_XETRA_EURONEXT": "Europe/Berlin",
    "UK_LSE": "Europe/London",
    "JP_TSE": "Asia/Tokyo",
    "HK_HKEX": "Asia/Hong_Kong",
    "KR_KRX": "Asia/Seoul",
    "SG_SGX": "Asia/Singapore",
    "GLOBAL_CRYPTO_247": "UTC",
    "GLOBAL_FX_SPOT": "America/New_York",
    "IN_NSE": "Asia/Kolkata",
    "AU_ASX": "Australia/Sydney",
    "CA_TSX": "America/Toronto",
    "TW_TWSE": "Asia/Taipei",
}

def get_global_exchange_session(exchange_code: str, utc_now: datetime | None = None) -> GlobalSessionStatus:
    code = (exchange_code or "").strip().upper()
    now_utc = utc_now.astimezone(timezone.utc) if utc_now is not None else datetime.now(timezone.utc)
    tz_name = _EXCHANGE_TZ.get(code, "UTC")
    local_dt = now_utc.astimezone(ZoneInfo(tz_name))
    ts_str = local_dt.strftime("%Y-%m-%d %H:%M %Z")
    wd = local_dt.weekday()
    mins = local_dt.hour * 60 + local_dt.minute

    if code == "GLOBAL_CRYPTO_247":
        return GlobalSessionStatus(code, ts_str, tz_name, "CONTINUOUS_OPEN", True, "24/7 uninterrupted global liquidity.")

    if code == "GLOBAL_FX_SPOT":
        if (wd == 4 and mins >= 17 * 60) or wd == 5 or (wd == 6 and mins < 17 * 60):
            return GlobalSessionStatus(code, ts_str, tz_name, "CLOSED", False, "Weekend FX market closure.")
        if 16 * 60 + 55 <= mins < 17 * 60 + 5:
            return GlobalSessionStatus(code, ts_str, tz_name, "MIDDAY_BREAK", False, "NY 17:00 FX daily rollover spread lock.")
        return GlobalSessionStatus(code, ts_str, tz_name, "CONTINUOUS_OPEN", True, "24/5 Interbank FX ECN active.")

    if code == "US_CME_FUTURES":
        if (wd == 4 and mins >= 16 * 60) or wd == 5 or (wd == 6 and mins < 17 * 60):
            return GlobalSessionStatus(code, ts_str, tz_name, "CLOSED", False, "CME weekend close.")
        if 16 * 60 <= mins < 17 * 60:
            return GlobalSessionStatus(code, ts_str, tz_name, "MIDDAY_BREAK", False, "CME daily 60-min maintenance halt.")
        return GlobalSessionStatus(code, ts_str, tz_name, "CONTINUOUS_OPEN", True, "CME Globex electronic session active.")

    if wd >= 5:
        return GlobalSessionStatus(code, ts_str, tz_name, "CLOSED", False, "Weekend market closure.")

    if code in ("VN_HOSE", "VN_HNX", "VN_UPCOM"):
        if code == "VN_HOSE" and 9 * 60 <= mins < 9 * 60 + 15:
            return GlobalSessionStatus(code, ts_str, tz_name, "AUCTION_LOCKED", False, "HOSE ATO opening call auction.")
        start_m = (9 * 60 + 15) if code == "VN_HOSE" else (9 * 60)
        if (start_m <= mins < 11 * 60 + 30) or (13 * 60 <= mins < 14 * 60 + 30):
            return GlobalSessionStatus(code, ts_str, tz_name, "CONTINUOUS_OPEN", True, f"{code} continuous matching active.")
        if 11 * 60 + 30 <= mins < 13 * 60:
            return GlobalSessionStatus(code, ts_str, tz_name, "MIDDAY_BREAK", False, "Vietnam midday lunch break.")
        if 14 * 60 + 30 <= mins < 14 * 60 + 45:
            return GlobalSessionStatus(code, ts_str, tz_name, "AUCTION_LOCKED", False, f"{code} closing call auction.")
        return GlobalSessionStatus(code, ts_str, tz_name, "CLOSED", False, f"{code} outside trading hours.")

    if code == "US_EQUITIES":
        if 9 * 60 + 30 <= mins < 16 * 60:
            return GlobalSessionStatus(code, ts_str, tz_name, "CONTINUOUS_OPEN", True, "NYSE/NASDAQ regular trading hours.")
        return GlobalSessionStatus(code, ts_str, tz_name, "CLOSED", False, "Outside NYSE/NASDAQ 09:30-16:00 ET regular session.")

    if code == "EU_XETRA_EURONEXT":
        if 9 * 60 <= mins < 17 * 60 + 30:
            return GlobalSessionStatus(code, ts_str, tz_name, "CONTINUOUS_OPEN", True, "XETRA/Euronext continuous trading active.")
        return GlobalSessionStatus(code, ts_str, tz_name, "CLOSED", False, "Outside EU 09:00-17:30 CET session.")

    if code == "UK_LSE":
        if 8 * 60 <= mins < 16 * 60 + 30:
            return GlobalSessionStatus(code, ts_str, tz_name, "CONTINUOUS_OPEN", True, "London Stock Exchange SETS active.")
        return GlobalSessionStatus(code, ts_str, tz_name, "CLOSED", False, "Outside LSE 08:00-16:30 London session.")

    if code == "JP_TSE":
        if (9 * 60 <= mins < 11 * 60 + 30) or (12 * 60 + 30 <= mins < 15 * 60 + 30):
            return GlobalSessionStatus(code, ts_str, tz_name, "CONTINUOUS_OPEN", True, "Tokyo Stock Exchange continuous session.")
        if 11 * 60 + 30 <= mins < 12 * 60 + 30:
            return GlobalSessionStatus(code, ts_str, tz_name, "MIDDAY_BREAK", False, "TSE midday recess (11:30-12:30 JST).")
        return GlobalSessionStatus(code, ts_str, tz_name, "CLOSED", False, "Outside TSE trading hours.")

    if code == "HK_HKEX":
        if (9 * 60 + 30 <= mins < 12 * 60) or (13 * 60 <= mins < 16 * 60):
            return GlobalSessionStatus(code, ts_str, tz_name, "CONTINUOUS_OPEN", True, "HKEX continuous trading active.")
        if 12 * 60 <= mins < 13 * 60:
            return GlobalSessionStatus(code, ts_str, tz_name, "MIDDAY_BREAK", False, "HKEX lunch break (12:00-13:00 HKT).")
        return GlobalSessionStatus(code, ts_str, tz_name, "CLOSED", False, "Outside HKEX trading hours.")

    if code == "KR_KRX":
        if 9 * 60 <= mins < 15 * 60 + 30:
            return GlobalSessionStatus(code, ts_str, tz_name, "CONTINUOUS_OPEN", True, "Korea Exchange continuous trading active.")
        return GlobalSessionStatus(code, ts_str, tz_name, "CLOSED", False, "Outside KRX 09:00-15:30 KST session.")

    if code == "SG_SGX":
        if (9 * 60 <= mins < 12 * 60) or (13 * 60 <= mins < 17 * 60):
            return GlobalSessionStatus(code, ts_str, tz_name, "CONTINUOUS_OPEN", True, "Singapore Exchange continuous trading active.")
        if 12 * 60 <= mins < 13 * 60:
            return GlobalSessionStatus(code, ts_str, tz_name, "MIDDAY_BREAK", False, "SGX midday break (12:00-13:00 SGT).")
        return GlobalSessionStatus(code, ts_str, tz_name, "CLOSED", False, "Outside SGX trading hours.")


    if code == "VN_DERIVATIVES":
        if 8 * 60 + 45 <= mins < 9 * 60:
            return GlobalSessionStatus(code, ts_str, tz_name, "AUCTION_LOCKED", False, "VN30F ATO opening auction.")
        if (9 * 60 <= mins < 11 * 60 + 30) or (13 * 60 <= mins < 14 * 60 + 30):
            return GlobalSessionStatus(code, ts_str, tz_name, "CONTINUOUS_OPEN", True, "VN30F continuous session active.")
        if 11 * 60 + 30 <= mins < 13 * 60:
            return GlobalSessionStatus(code, ts_str, tz_name, "MIDDAY_BREAK", False, "VN30F midday break.")
        if 14 * 60 + 30 <= mins < 14 * 60 + 45:
            return GlobalSessionStatus(code, ts_str, tz_name, "AUCTION_LOCKED", False, "VN30F ATC closing auction.")
        return GlobalSessionStatus(code, ts_str, tz_name, "CLOSED", False, "VN30F outside trading hours.")

    if code == "VN_MXV_COMMODITIES":
        return GlobalSessionStatus(code, ts_str, tz_name, "CONTINUOUS_OPEN", True, "MXV interconnected commodity session active.")

    if code == "IN_NSE":
        if 9 * 60 + 15 <= mins < 15 * 60 + 30:
            return GlobalSessionStatus(code, ts_str, tz_name, "CONTINUOUS_OPEN", True, "NSE India continuous trading active.")
        return GlobalSessionStatus(code, ts_str, tz_name, "CLOSED", False, "Outside NSE 09:15-15:30 IST session.")

    if code == "AU_ASX":
        if 10 * 60 <= mins < 16 * 60:
            return GlobalSessionStatus(code, ts_str, tz_name, "CONTINUOUS_OPEN", True, "ASX continuous trading active.")
        return GlobalSessionStatus(code, ts_str, tz_name, "CLOSED", False, "Outside ASX 10:00-16:00 Sydney session.")

    if code == "CA_TSX":
        if 9 * 60 + 30 <= mins < 16 * 60:
            return GlobalSessionStatus(code, ts_str, tz_name, "CONTINUOUS_OPEN", True, "TSX continuous trading active.")
        return GlobalSessionStatus(code, ts_str, tz_name, "CLOSED", False, "Outside TSX 09:30-16:00 Toronto session.")

    if code == "TW_TWSE":
        if 9 * 60 <= mins < 13 * 60 + 30:
            return GlobalSessionStatus(code, ts_str, tz_name, "CONTINUOUS_OPEN", True, "TWSE continuous trading active.")
        return GlobalSessionStatus(code, ts_str, tz_name, "CLOSED", False, "Outside TWSE 09:00-13:30 Taipei session.")

    return GlobalSessionStatus(code, ts_str, tz_name, "CLOSED", False, f"Unknown exchange {code}.")
