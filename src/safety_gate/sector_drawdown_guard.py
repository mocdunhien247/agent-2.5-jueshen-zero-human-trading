import math
from dataclasses import dataclass
from typing import Dict, Optional
from src.safety_gate.pre_action_verifier import SafeActionEnvelope


DEFAULT_SECTOR_MAP: Dict[str, str] = {
    # Vietnam HOSE / VN30 Clusters
    "VCB.VN": "VN_BANKING",
    "MBB.VN": "VN_BANKING",
    "SHB.VN": "VN_BANKING",
    "BID.VN": "VN_BANKING",
    "CTG.VN": "VN_BANKING",
    "TCB.VN": "VN_BANKING",
    "ACB.VN": "VN_BANKING",
    "HPG.VN": "VN_MATERIALS_INDUSTRIAL",
    "VIC.VN": "VN_REAL_ESTATE",
    "VHM.VN": "VN_REAL_ESTATE",
    "FPT.VN": "VN_TECH_RETAIL",
    "MWG.VN": "VN_TECH_RETAIL",
    "VNM.VN": "VN_CONSUMER",
    "VIX.VN": "VN_SECURITIES",
    "HAG.VN": "VN_AGRI",
    # Crypto Perps / Spot
    "BTCUSDT": "CRYPTO_L1",
    "ETHUSDT": "CRYPTO_L1",
    "SOLUSDT": "CRYPTO_L1",
    "BNBUSDT": "CRYPTO_L1",
    # Global Equities
    "SPY": "US_BROAD_INDEX",
    "QQQ": "US_TECH_INDEX",
    "7203.T": "ASIA_BLUECHIP",
    "005930.KS": "ASIA_BLUECHIP",
    "0700.HK": "ASIA_BLUECHIP",
}


@dataclass(frozen=True)
class SectorDrawdownState:
    session_start_equity_usd: float
    current_equity_usd: float
    sector_exposures_usd: Dict[str, float]


class DailyDrawdownAndSectorGuard:
    """O(1) deterministic intraday drawdown & sector concentration containment guard."""

    def __init__(
        self,
        max_daily_dd_pct: float = 0.03,
        max_sector_allocation_pct: float = 0.35,
        sector_map: Optional[Dict[str, str]] = None,
    ):
        self.max_daily_dd_pct = max(0.005, min(0.25, max_daily_dd_pct))
        self.max_sector_allocation_pct = max(0.05, min(1.0, max_sector_allocation_pct))
        self.sector_map = dict(DEFAULT_SECTOR_MAP)
        if sector_map:
            self.sector_map.update(sector_map)

    def resolve_sector(self, symbol: str) -> str:
        clean = symbol.strip().upper()
        if clean in self.sector_map:
            return self.sector_map[clean]
        if clean.endswith(".VN"):
            return "VN_OTHER"
        if clean.endswith("USDT"):
            return "CRYPTO_OTHER"
        return "GLOBAL_OTHER"

    def enforce_bounds(
        self,
        envelope: SafeActionEnvelope,
        symbol: str,
        state: SectorDrawdownState,
    ) -> SafeActionEnvelope:
        if envelope.max_position_usd <= 0.0:
            return envelope

        start_eq = state.session_start_equity_usd
        curr_eq = state.current_equity_usd
        if not (math.isfinite(start_eq) and start_eq > 0.0 and math.isfinite(curr_eq) and curr_eq > 0.0):
            return SafeActionEnvelope(
                allowed_actions=["HOLD", "REDUCE_ONLY"],
                max_position_usd=0.0,
                lock_reason="INVALID_EQUITY_TELEMETRY",
                latency_ms=envelope.latency_ms,
            )

        # 1. Intraday Daily Max Drawdown Circuit Lock
        daily_dd = max(0.0, (start_eq - curr_eq) / start_eq)
        if daily_dd >= self.max_daily_dd_pct:
            return SafeActionEnvelope(
                allowed_actions=["HOLD", "REDUCE_ONLY"],
                max_position_usd=0.0,
                lock_reason=f"DAILY_MAXDD_LOCK_{daily_dd:.2%}",
                latency_ms=envelope.latency_ms,
            )

        # 2. Sector / Correlated Cluster Concentration Cap
        sector = self.resolve_sector(symbol)
        current_sector_usd = max(0.0, float(state.sector_exposures_usd.get(sector, 0.0)))
        max_sector_usd = curr_eq * self.max_sector_allocation_pct
        remaining_sector_usd = round(max(0.0, max_sector_usd - current_sector_usd), 2)

        if remaining_sector_usd <= 0.0:
            return SafeActionEnvelope(
                allowed_actions=["HOLD", "REDUCE_ONLY"],
                max_position_usd=0.0,
                lock_reason=f"SECTOR_CAP_LOCK_{sector}",
                latency_ms=envelope.latency_ms,
            )

        capped_usd = min(envelope.max_position_usd, remaining_sector_usd)
        reason = envelope.lock_reason
        if capped_usd < envelope.max_position_usd and reason == "NONE":
            reason = f"SECTOR_THROTTLED_{sector}"

        return SafeActionEnvelope(
            allowed_actions=envelope.allowed_actions,
            max_position_usd=capped_usd,
            lock_reason=reason,
            latency_ms=envelope.latency_ms,
        )
