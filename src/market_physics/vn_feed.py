import json
import urllib.parse
import urllib.request
from src.safety_gate.pre_action_verifier import MarketTelemetry
from src.safety_gate.contagion_guard import PortfolioRiskState

VND_PER_USD = 25_450.0
VN30_FALLBACK_VND = {
    "FPT.VN": 148_500.0, "VIC.VN": 41_200.0, "HPG.VN": 27_400.0,
    "VCB.VN": 93_500.0, "VNM.VN": 64_800.0, "MWG.VN": 61_500.0, "MBB.VN": 24_200.0, "VIX.VN": 11_400.0, "SHB.VN": 10_350.0, "HAG.VN": 11_800.0,
}

def build_vn_market_telemetry(symbol: str, last_vnd: float, ref_vnd: float, high_vnd: float, low_vnd: float, vol_shares: float, locked_cap_ratio: float):
    ceil_vnd = ref_vnd * 1.07
    floor_vnd = ref_vnd * 0.93
    up_dist = round(max(0.001, (ceil_vnd - last_vnd) / max(ref_vnd, 1.0)), 4)
    down_dist = round(max(0.001, (last_vnd - floor_vnd) / max(ref_vnd, 1.0)), 4)
    pct_change = ((last_vnd - ref_vnd) / max(ref_vnd, 1.0)) * 100.0
    intraday_range = (high_vnd - low_vnd) / max(last_vnd, 1.0)

    ood_score = round(min(1.0, max(0.05, intraday_range * 6.0 + abs(pct_change) / 14.0)), 3)
    spoofing_ratio = round(min(0.95, max(0.06, intraday_range * 3.0)), 3)
    depth_usd = round(max(80_000.0, (vol_shares * last_vnd / VND_PER_USD) * 0.002), 2)
    corr = round(min(0.98, max(0.25, 0.40 + abs(pct_change) / 12.0)), 3)

    tel = MarketTelemetry(ood_score, spoofing_ratio, depth_usd, up_dist, down_dist, locked_cap_ratio, round(max(0.0, -pct_change / 150.0), 4))
    port = PortfolioRiskState(3, corr, round(max(0.0, -pct_change / 200.0), 4), 0.45)
    return round(pct_change, 2), round(vol_shares * last_vnd / VND_PER_USD, 2), tel, port

def fetch_vn_equity_telemetry(symbol: str, locked_cap_ratio: float = 0.25):
    import urllib.parse, urllib.request
    from src.market_physics.live_feed import LiveMarketSnapshot
    sym = symbol.upper()
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range=1d&interval=5m"
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=4.0) as r:
            m = json.loads(r.read().decode())["chart"]["result"][0]["meta"]
        lp = float(m.get("regularMarketPrice") or m.get("previousClose"))
        rp = float(m.get("chartPreviousClose") or m.get("previousClose") or lp)
        hp, lo, v = float(m.get("regularMarketDayHigh") or lp), float(m.get("regularMarketDayLow") or lp), float(m.get("regularMarketVolume") or 1.5e6)
        src = "HOSE_VN30_LIVE_FEED"
    except Exception:
        lp = rp = hp = lo = VN30_FALLBACK_VND.get(sym, 50000.0)
        v, src = 2e6, "HOSE_VN30_FALLBACK_ENGINE"
    pct, vusd, tel, port = build_vn_market_telemetry(sym, lp, rp, hp, lo, v, locked_cap_ratio)
    return LiveMarketSnapshot(sym, round(lp, 2), pct, vusd, tel, port, src)
