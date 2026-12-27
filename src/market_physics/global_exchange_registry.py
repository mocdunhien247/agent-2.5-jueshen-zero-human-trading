from __future__ import annotations
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class GlobalExchangeSpec:
    exchange_code: str
    region: str
    settlement_cycle: str
    lot_size: int
    allow_fractional: bool
    daily_band_pct: float | None
    circuit_breaker_rule: str
    max_retail_leverage: float
    regulator: str
    max_orders_per_sec: int
    special_microstructure_note: str

GLOBAL_EXCHANGES: dict[str, GlobalExchangeSpec] = {
    "VN_HOSE": GlobalExchangeSpec(
        exchange_code="VN_HOSE",
        region="Vietnam (HOSE / HNX / VSD)",
        settlement_cycle="T+2.5",
        lot_size=100,
        allow_fractional=False,
        daily_band_pct=7.0,
        circuit_breaker_rule="Hard ±7.0% daily price band; ATO/ATC periodic call auctions lock order cancellation.",
        max_retail_leverage=1.0,
        regulator="SSC Vietnam (Circular 13/2017 & 73/2020/TT-BTC)",
        max_orders_per_sec=2,
        special_microstructure_note="Split even lots (100x) and odd lots (1-99); hedge T+2.5 lockup via VN30F1M.",
    ),
    "US_EQUITIES": GlobalExchangeSpec(
        exchange_code="US_EQUITIES",
        region="United States (NYSE / NASDAQ)",
        settlement_cycle="T+1",
        lot_size=1,
        allow_fractional=True,
        daily_band_pct=None,
        circuit_breaker_rule="S&P 500 MWCB (-7%/-13%/-20%) & single-stock LULD 5-minute dynamic bands.",
        max_retail_leverage=1.0,
        regulator="SEC / FINRA (Rule 15c3-5 Market Access & PDT Rule)",
        max_orders_per_sec=10,
        special_microstructure_note="SEC T+1 settlement; cash-account 1.0x default avoids PDT $25k lockouts.",
    ),
    "US_CME_FUTURES": GlobalExchangeSpec(
        exchange_code="US_CME_FUTURES",
        region="United States (CME / COMEX / NYMEX)",
        settlement_cycle="T+0",
        lot_size=1,
        allow_fractional=False,
        daily_band_pct=7.0,
        circuit_breaker_rule="Globex Dynamic Circuit Breakers & 5%/7% overnight velocity logic.",
        max_retail_leverage=2.0,
        regulator="CFTC / NFA",
        max_orders_per_sec=15,
        special_microstructure_note="23/5 electronic Globex session; strict initial/maintenance margin buffer.",
    ),
    "EU_XETRA_EURONEXT": GlobalExchangeSpec(
        exchange_code="EU_XETRA_EURONEXT",
        region="Europe (XETRA / Euronext / LSE)",
        settlement_cycle="T+2",
        lot_size=1,
        allow_fractional=False,
        daily_band_pct=None,
        circuit_breaker_rule="Dynamic Volatility Interruption (±3% to ±5% triggers 2-5 min protective auction).",
        max_retail_leverage=1.0,
        regulator="ESMA / MiFID II (RTS 6 Algorithmic Controls)",
        max_orders_per_sec=10,
        special_microstructure_note="Enforces MiFID II Order-to-Trade Ratio (OTR) & kill-switch audit trail.",
    ),
    "JP_TSE": GlobalExchangeSpec(
        exchange_code="JP_TSE",
        region="Japan (Tokyo Stock Exchange - JPX)",
        settlement_cycle="T+2",
        lot_size=100,
        allow_fractional=False,
        daily_band_pct=15.0,
        circuit_breaker_rule="Price-tiered Daily Price Limits & Special Quote (Tokubetsu Kehai) sequential widening.",
        max_retail_leverage=1.0,
        regulator="JFSA / JPX",
        max_orders_per_sec=8,
        special_microstructure_note="Mandatory 100-share unit (Tangen-kabu) & midday break (11:30-12:30 JST).",
    ),
    "HK_HKEX": GlobalExchangeSpec(
        exchange_code="HK_HKEX",
        region="Hong Kong (HKEX)",
        settlement_cycle="T+2",
        lot_size=100,
        allow_fractional=False,
        daily_band_pct=None,
        circuit_breaker_rule="Volatility Control Mechanism (VCM: ±5% within 5 mins triggers 5-min cooling-off).",
        max_retail_leverage=1.0,
        regulator="SFC Hong Kong",
        max_orders_per_sec=8,
        special_microstructure_note="Spread table depends on price tier; midday lunch break (12:00-13:00 HKT).",
    ),
    "GLOBAL_CRYPTO_247": GlobalExchangeSpec(
        exchange_code="GLOBAL_CRYPTO_247",
        region="Global 24/7 Spot & Perpetuals (Binance / Institutional)",
        settlement_cycle="T+0",
        lot_size=1,
        allow_fractional=True,
        daily_band_pct=None,
        circuit_breaker_rule="Mark-Price Index protection, 8h Funding Rate & Auto-Deleveraging (ADL) guard.",
        max_retail_leverage=2.0,
        regulator="Institutional Risk Mandate (Zero-Liquidation Cap)",
        max_orders_per_sec=10,
        special_microstructure_note="Continuous 24/7 liquidity; enforces Friction Guard (Maker/Taker + Half-Spread).",
    ),
}

@dataclass(frozen=True)
class GlobalOrderComplianceVerdict:
    approved: bool
    exchange_code: str
    regulator: str
    settlement_cycle: str
    normalized_qty: float
    reason: str

def validate_global_exchange_order(
    exchange_code: str,
    qty: float,
    price: float,
    ref_price: float,
    leverage: float = 1.0,
    orders_per_sec: int = 1,
) -> GlobalOrderComplianceVerdict:
    key = (exchange_code or "").strip().upper()
    spec = GLOBAL_EXCHANGES.get(key)
    if spec is None:
        return GlobalOrderComplianceVerdict(False, key or "UNKNOWN", "UNKNOWN", "N/A", 0.0, f"UNSUPPORTED_EXCHANGE({key})")

    if not all(math.isfinite(float(x)) and float(x) > 0 for x in (qty, price, ref_price, leverage)):
        return GlobalOrderComplianceVerdict(False, spec.exchange_code, spec.regulator, spec.settlement_cycle, 0.0, "INVALID_NUMERIC_PARAMS")

    if leverage > spec.max_retail_leverage + 1e-9:
        return GlobalOrderComplianceVerdict(
            False, spec.exchange_code, spec.regulator, spec.settlement_cycle, 0.0,
            f"LEVERAGE_EXCEEDS_REGIME_CAP({leverage:.2f}x > {spec.max_retail_leverage:.2f}x)"
        )

    if orders_per_sec > spec.max_orders_per_sec:
        return GlobalOrderComplianceVerdict(
            False, spec.exchange_code, spec.regulator, spec.settlement_cycle, 0.0,
            f"EXCHANGE_THROTTLE_BREACH({orders_per_sec}/s > {spec.max_orders_per_sec}/s)"
        )

    if spec.daily_band_pct is not None:
        upper = ref_price * (1.0 + spec.daily_band_pct / 100.0) + 1e-6
        lower = ref_price * (1.0 - spec.daily_band_pct / 100.0) - 1e-6
        if price < lower or price > upper:
            return GlobalOrderComplianceVerdict(
                False, spec.exchange_code, spec.regulator, spec.settlement_cycle, 0.0,
                f"DAILY_PRICE_BAND_BREACH(±{spec.daily_band_pct}%)"
            )

    norm_qty = float(qty) if spec.allow_fractional else float(int(qty))
    if norm_qty <= 0:
        return GlobalOrderComplianceVerdict(False, spec.exchange_code, spec.regulator, spec.settlement_cycle, 0.0, "ZERO_LOT_AFTER_ROUNDING")

    if spec.exchange_code == "JP_TSE" and int(norm_qty) % spec.lot_size != 0:
        return GlobalOrderComplianceVerdict(
            False, spec.exchange_code, spec.regulator, spec.settlement_cycle, 0.0,
            "JP_TSE_REQUIRES_100_SHARE_TANGEN_LOT"
        )

    return GlobalOrderComplianceVerdict(
        True, spec.exchange_code, spec.regulator, spec.settlement_cycle, norm_qty,
        f"COMPLIANT_{spec.exchange_code}_{spec.settlement_cycle}"
    )

GLOBAL_EXCHANGES.update({
    "VN_HNX": GlobalExchangeSpec(
        exchange_code="VN_HNX",
        region="Vietnam (Hanoi Stock Exchange - HNX)",
        settlement_cycle="T+2.5",
        lot_size=100,
        allow_fractional=False,
        daily_band_pct=10.0,
        circuit_breaker_rule="Hard ±10.0% daily price band; PLO post-close matching lock.",
        max_retail_leverage=1.0,
        regulator="SSC Vietnam (Circular 13/2017 & 73/2020/TT-BTC)",
        max_orders_per_sec=2,
        special_microstructure_note="Even lots (100x) and odd lots (1-99); strict T+2.5 settlement lock.",
    ),
    "VN_UPCOM": GlobalExchangeSpec(
        exchange_code="VN_UPCOM",
        region="Vietnam (UPCoM Market)",
        settlement_cycle="T+2.5",
        lot_size=100,
        allow_fractional=False,
        daily_band_pct=15.0,
        circuit_breaker_rule="Hard ±15.0% daily price band around weighted-average reference price.",
        max_retail_leverage=1.0,
        regulator="SSC Vietnam / HNX",
        max_orders_per_sec=2,
        special_microstructure_note="Wide ±15% band requires tighter OOD & liquidity depth verification.",
    ),
    "UK_LSE": GlobalExchangeSpec(
        exchange_code="UK_LSE",
        region="United Kingdom (London Stock Exchange - LSE)",
        settlement_cycle="T+2",
        lot_size=1,
        allow_fractional=False,
        daily_band_pct=None,
        circuit_breaker_rule="SETS Dynamic Price Monitoring Extensions (5-min volatility auction).",
        max_retail_leverage=1.0,
        regulator="FCA UK",
        max_orders_per_sec=10,
        special_microstructure_note="Quoted in GBX/GBP; enforces OTR throttle & intraday auction locks.",
    ),
    "KR_KRX": GlobalExchangeSpec(
        exchange_code="KR_KRX",
        region="South Korea (Korea Exchange - KOSPI / KOSDAQ)",
        settlement_cycle="T+2",
        lot_size=1,
        allow_fractional=False,
        daily_band_pct=30.0,
        circuit_breaker_rule="±30.0% daily price limit + 3-stage KOSPI Circuit Breakers (8%/15%/20%) & Sidecar.",
        max_retail_leverage=1.0,
        regulator="FSC / FSS South Korea",
        max_orders_per_sec=8,
        special_microstructure_note="Single-share unit on KOSPI/KOSDAQ; strict short-sale & Sidecar guards.",
    ),
    "SG_SGX": GlobalExchangeSpec(
        exchange_code="SG_SGX",
        region="Singapore (Singapore Exchange - SGX)",
        settlement_cycle="T+2",
        lot_size=100,
        allow_fractional=False,
        daily_band_pct=None,
        circuit_breaker_rule="SGX Dynamic Circuit Breaker (±10% reference band triggers 5-min cooling-off).",
        max_retail_leverage=1.0,
        regulator="MAS Singapore",
        max_orders_per_sec=10,
        special_microstructure_note="100-unit board lot; midday break (12:00-13:00 SGT).",
    ),
    "GLOBAL_FX_SPOT": GlobalExchangeSpec(
        exchange_code="GLOBAL_FX_SPOT",
        region="Global Interbank FX Spot (24/5 OTC / ECN)",
        settlement_cycle="T+2",
        lot_size=1000,
        allow_fractional=True,
        daily_band_pct=None,
        circuit_breaker_rule="ECN Last-Look rejection guard & spread-spike deferral gate.",
        max_retail_leverage=2.0,
        regulator="FX Global Code (BIS)",
        max_orders_per_sec=12,
        special_microstructure_note="24/5 continuous session (Mon 05:00 SYD - Fri 17:00 NY); rollover spread lock.",
    ),
})

GLOBAL_EXCHANGES.update({
    "VN_DERIVATIVES": GlobalExchangeSpec(
        exchange_code="VN_DERIVATIVES",
        region="Vietnam (VN30F Index Futures / VSD)",
        settlement_cycle="T+0",
        lot_size=1,
        allow_fractional=False,
        daily_band_pct=7.0,
        circuit_breaker_rule="Hard ±7.0% daily price band; ATO (08:45-09:00) & ATC (14:30-14:45 ICT); VSD IM guard.",
        max_retail_leverage=4.0,
        regulator="SSC Vietnam / VSD Clearing",
        max_orders_per_sec=5,
        special_microstructure_note="T+0 intraday long/short; enforces VSD Initial Margin buffer (17.5%-25%).",
    ),
    "VN_MXV_COMMODITIES": GlobalExchangeSpec(
        exchange_code="VN_MXV_COMMODITIES",
        region="Vietnam (Mercantile Exchange of Vietnam - MXV)",
        settlement_cycle="T+0",
        lot_size=1,
        allow_fractional=False,
        daily_band_pct=None,
        circuit_breaker_rule="Interconnected CBOT/ICE/LME/NYMEX price limits & intraday margin call protection.",
        max_retail_leverage=3.0,
        regulator="Ministry of Industry and Trade (MOIT Vietnam) / MXV",
        max_orders_per_sec=5,
        special_microstructure_note="Physical-delivery cutoff block before First Notice Day (FND); VND/USD margining.",
    ),
    "IN_NSE": GlobalExchangeSpec(
        exchange_code="IN_NSE",
        region="India (National Stock Exchange - NSE / NIFTY)",
        settlement_cycle="T+1",
        lot_size=1,
        allow_fractional=False,
        daily_band_pct=20.0,
        circuit_breaker_rule="Index-wide market circuit breakers (10%/15%/20%) & T+1 rolling settlement.",
        max_retail_leverage=1.0,
        regulator="SEBI India",
        max_orders_per_sec=10,
        special_microstructure_note="UTC+5:30 half-hour timezone alignment (09:15-15:30 IST); INR denominated.",
    ),
    "AU_ASX": GlobalExchangeSpec(
        exchange_code="AU_ASX",
        region="Australia (Australian Securities Exchange - ASX)",
        settlement_cycle="T+2",
        lot_size=1,
        allow_fractional=False,
        daily_band_pct=None,
        circuit_breaker_rule="ASX Anomalous Order Threshold (AOT) & 2-minute volatility trading pause.",
        max_retail_leverage=1.0,
        regulator="ASIC Australia",
        max_orders_per_sec=10,
        special_microstructure_note="AUD denominated; staggered opening (10:00-16:00 Sydney time).",
    ),
    "CA_TSX": GlobalExchangeSpec(
        exchange_code="CA_TSX",
        region="Canada (Toronto Stock Exchange - TSX)",
        settlement_cycle="T+1",
        lot_size=1,
        allow_fractional=False,
        daily_band_pct=None,
        circuit_breaker_rule="IIROC Single-Stock Circuit Breakers (±10% in 5 mins) & Market-Wide MWCB.",
        max_retail_leverage=1.0,
        regulator="CIRO / OSC Canada",
        max_orders_per_sec=10,
        special_microstructure_note="T+1 settlement aligned with US; CAD denominated.",
    ),
    "TW_TWSE": GlobalExchangeSpec(
        exchange_code="TW_TWSE",
        region="Taiwan (Taiwan Stock Exchange - TWSE)",
        settlement_cycle="T+2",
        lot_size=1000,
        allow_fractional=False,
        daily_band_pct=10.0,
        circuit_breaker_rule="Hard ±10.0% daily price limit + 2-minute intraday price stabilization cooling-off.",
        max_retail_leverage=1.0,
        regulator="FSC Taiwan",
        max_orders_per_sec=8,
        special_microstructure_note="1,000-share board lot standard; continuous session (09:00-13:30 TST).",
    ),
})
