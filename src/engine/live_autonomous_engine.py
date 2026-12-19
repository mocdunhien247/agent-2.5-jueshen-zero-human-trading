import math
from dataclasses import dataclass
from src.market_physics.market_spec import MarketSpec
from src.market_physics.live_feed import LiveMarketSnapshot
from src.safety_gate.pre_action_verifier import PreActionGate
from src.safety_gate.contagion_guard import ContagionGuard
from src.safety_gate.hysteresis_recovery import HysteresisRecoveryController
from src.safety_gate.sector_drawdown_guard import DailyDrawdownAndSectorGuard, SectorDrawdownState
from src.ai_policy.constrained_agent import ConstrainedJueshenAgent, AIProposal, ExecutedDecision
from src.execution.smart_order_router import SmartOrderRouter, ExecutionPlan
from src.audit.forensic_logger import ForensicAuditLogger, ForensicSnapshot
from src.risk.volatility_sizer import DynamicVolatilitySizer
from src.market_physics.failover_cache import FailoverTTLCache


@dataclass
class AutonomousCycleReport:
    market: LiveMarketSnapshot
    proposal: AIProposal
    decision: ExecutedDecision
    execution_plan: ExecutionPlan
    safe_cap_usd: float
    lock_reason: str
    gate_latency_ms: float
    snapshot: ForensicSnapshot


class AutonomousJueshenEngine:
    """End-to-end autonomous trading safety & execution engine."""

    def __init__(self, initial_capital_usd: float = 100_000.0, max_allowed_uq: float = 0.35):
        self.capital_usd = initial_capital_usd
        self.gate = PreActionGate()
        self.contagion = ContagionGuard()
        self.sector_dd_guard = DailyDrawdownAndSectorGuard()
        self.session_start_equity_usd = initial_capital_usd
        self.sector_exposures_usd = {}
        self.recovery = HysteresisRecoveryController(unlock_ood_threshold=0.45, required_stable_ticks=2)
        self.agent = ConstrainedJueshenAgent(max_allowed_uq=max_allowed_uq)
        self.router = SmartOrderRouter()
        self.audit = ForensicAuditLogger(persist_path="live_forensic_ledger.json")
        self.sizer = DynamicVolatilitySizer(max_risk_per_trade=0.01, target_atr_pct=0.02, kelly_multiplier=0.25)
        self.feed_cache = FailoverTTLCache(ttl_seconds=5.0)
        self.last_sizing_scale = 1.0
        self.last_sizing_reason = "INIT"

    def generate_ai_proposal(self, market: LiveMarketSnapshot) -> AIProposal:
        # Momentum + mean-reversion signal generator with epistemic uncertainty estimation
        chg = market.price_change_pct_24h
        ood = market.telemetry.ood_score
        if not (math.isfinite(chg) and math.isfinite(ood) and math.isfinite(self.capital_usd) and self.capital_usd > 0):
            return AIProposal(action="HOLD", size_usd=0.0, uncertainty_uq=1.0)
        atr_est = max(0.01, abs(chg) / 100.0)
        sizing = self.sizer.compute_size(equity_usd=self.capital_usd, atr_pct=atr_est, win_prob=0.58, payoff_ratio=1.6)
        if chg > 0.5:
            action = "BUY"
            raw_size = sizing.approved_usd
        elif chg < -0.5:
            action = "SELL"
            raw_size = sizing.approved_usd
        else:
            action = "HOLD"
            raw_size = 0.0
        uq = round(min(0.90, 0.12 + market.telemetry.ood_score * 0.35), 3)
        self.last_sizing_scale = sizing.vol_scale
        self.last_sizing_reason = sizing.reason
        return AIProposal(action=action, size_usd=raw_size, uncertainty_uq=uq)

    def run_cycle(self, spec: MarketSpec, market: LiveMarketSnapshot, custom_proposal: AIProposal = None) -> AutonomousCycleReport:
        proposal = custom_proposal or self.generate_ai_proposal(market)
        env1 = self.gate.verify_and_bound(market.telemetry, spec)
        env2 = self.contagion.enforce_portfolio_bounds(env1, market.portfolio)
        env3 = self.recovery.apply_recovery_policy(env2, market.telemetry.ood_score)
        dd_state = SectorDrawdownState(
            session_start_equity_usd=self.session_start_equity_usd,
            current_equity_usd=self.capital_usd,
            sector_exposures_usd=self.sector_exposures_usd,
        )
        target_symbol = getattr(market, "symbol", None) or getattr(spec, "symbol", None) or spec.venue_name
        final_env = self.sector_dd_guard.enforce_bounds(env3, target_symbol, dd_state)
        decision = self.agent.execute_within_envelope(proposal, final_env)
        plan = self.router.plan_execution(
            decision.final_size_usd,
            market.telemetry.effective_depth_usd,
            spec.taker_fee_bps,
        )
        snap = self.audit.capture(spec.venue_name, market.telemetry, final_env, proposal, decision)
        return AutonomousCycleReport(
            market=market,
            proposal=proposal,
            decision=decision,
            execution_plan=plan,
            safe_cap_usd=final_env.max_position_usd,
            lock_reason=final_env.lock_reason,
            gate_latency_ms=final_env.latency_ms,
            snapshot=snap,
        )
