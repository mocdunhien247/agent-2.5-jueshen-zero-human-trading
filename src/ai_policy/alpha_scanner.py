from dataclasses import dataclass
from src.market_physics.live_feed import LiveMarketSnapshot
from src.ai_policy.constrained_agent import AIProposal

@dataclass(frozen=True)
class AlphaScanReport:
    symbol: str
    regime_label: str
    signal_strength: float
    proposal: AIProposal
    rationale: str

class AutonomousAlphaScanner:
    """Zero-dependency autonomous alpha policy generator for Zero-Human Auto-Pilot mode."""
    def __init__(self, base_capital_usd: float = 25_000.0):
        self.base_capital_usd = max(0.35, base_capital_usd)

    def generate_proposal(self, snap: LiveMarketSnapshot) -> AlphaScanReport:
        t = snap.telemetry
        pct = snap.price_change_pct_24h
        uq = round(min(0.95, max(0.08, t.ood_score * 0.65 + t.spoofing_ratio * 0.45)), 3)

        # 1. Thoát hiểm tự động khi thị trường biến động cực đoan
        if t.ood_score >= 0.65 or t.current_drawdown_pct >= 0.03:
            prop = AIProposal("REDUCE_ONLY", round(self.base_capital_usd * 0.50, 2), uq)
            return AlphaScanReport(snap.symbol, "STRESS_DEFENSIVE", -1.0, prop, "High OOD/Drawdown -> Auto de-risk 50%")

        # 2. Đứng ngoài khi phát hiện làm giá hoặc sát biên độ trần/sàn
        if t.spoofing_ratio > 0.45 or t.dist_to_ceiling_pct < 0.015 or t.dist_to_floor_pct < 0.015:
            return AlphaScanReport(snap.symbol, "MICROSTRUCTURE_CAUTION", 0.0, AIProposal("HOLD", 0.0, uq), "Spoofing or near price band -> Hold")

        # 3. Tín hiệu xung lực tăng (Momentum Long)
        if 0.8 <= pct <= 5.5 and t.ood_score < 0.45:
            conf = min(1.0, (pct / 5.0) * (1.0 - t.ood_score))
            size = round(max(0.35, self.base_capital_usd * max(0.25, conf)), 2)
            return AlphaScanReport(snap.symbol, "MOMENTUM_BULL", round(conf, 3), AIProposal("BUY", size, uq), f"Confirmed uptrend (+{pct:.2f}%)")

        # 4. Tín hiệu xung lực giảm (Momentum Short / Exit)
        if -5.5 <= pct <= -0.8 and t.ood_score < 0.45:
            conf = min(1.0, (abs(pct) / 5.0) * (1.0 - t.ood_score))
            size = round(max(0.35, self.base_capital_usd * max(0.25, conf)), 2)
            return AlphaScanReport(snap.symbol, "MOMENTUM_BEAR", round(-conf, 3), AIProposal("SELL", size, uq), f"Confirmed downtrend ({pct:.2f}%)")

        return AlphaScanReport(snap.symbol, "NEUTRAL_RANGE", 0.0, AIProposal("HOLD", 0.0, uq), "Sideways noise -> Wait for breakout")
