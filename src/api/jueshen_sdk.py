from dataclasses import dataclass
from typing import Optional
from src.safety_gate.friction_guard import check_net_edge_above_friction
from src.safety_gate.jurisdiction_guard import validate_jurisdiction_compliance
from src.market_physics.market_spec import MarketSpec
from src.safety_gate.pre_action_verifier import PreActionGate, MarketTelemetry
from src.safety_gate.contagion_guard import ContagionGuard, PortfolioRiskState
from src.ai_policy.constrained_agent import ConstrainedJueshenAgent, AIProposal, ExecutedDecision
from src.execution.smart_order_router import SmartOrderRouter, ExecutionPlan
from src.audit.forensic_logger import AuditFailClosedError, ForensicAuditLogger, ForensicSnapshot


@dataclass
class SDKVerificationResult:
    decision: ExecutedDecision
    execution_plan: ExecutionPlan
    lock_reason: str
    gate_latency_ms: float
    safe_cap_usd: float
    audit_snapshot: Optional[ForensicSnapshot]
    execution_mode: str = "PAPER_ONLY"
    live_execution: bool = False


class JueshenSafetySDK:
    """Plug-and-play commercial safety middleware (< 1.0 ms) for external trading bots."""

    def __init__(
        self,
        max_allowed_uq: float = 0.35,
        audit_persist_path: Optional[str] = "audit_trail_log.json",
    ):
        self.gate = PreActionGate()
        self.contagion = ContagionGuard()
        self.agent = ConstrainedJueshenAgent(max_allowed_uq=max_allowed_uq)
        self.router = SmartOrderRouter()
        self.audit_logger = ForensicAuditLogger(persist_path=audit_persist_path)

    def verify_and_route_order(
        self,
        spec: MarketSpec,
        telemetry: MarketTelemetry,
        portfolio: PortfolioRiskState,
        proposal: AIProposal,
    ) -> SDKVerificationResult:
        env1 = self.gate.verify_and_bound(telemetry, spec)
        env2 = self.contagion.enforce_portfolio_bounds(env1, portfolio)
        _exp_edge = getattr(proposal, "expected_edge_bps", None)
        _comm_bps = getattr(spec, "fee_bps", 1.5)
        _sprd_bps = getattr(telemetry, "spread_bps", 2.0)
        _slip_bps = getattr(proposal, "estimated_slippage_bps", 1.0)
        check_net_edge_above_friction(_exp_edge, _comm_bps, _sprd_bps, _slip_bps)

        decision = self.agent.execute_within_envelope(proposal, env2)
        plan = self.router.plan_execution(
            decision.final_size_usd,
            telemetry.effective_depth_usd,
            spec.taker_fee_bps,
        )

        try:
            snap = self.audit_logger.capture(spec.venue_name, telemetry, env2, proposal, decision)
        except AuditFailClosedError as exc:
            decision = ExecutedDecision(
                status="BLOCKED_PRE_ACTION",
                final_action="HOLD",
                final_size_usd=0.0,
                reason=f"AUDIT_FAIL_CLOSED: {exc}",
            )
            plan = self.router.plan_execution(0.0, telemetry.effective_depth_usd, spec.taker_fee_bps)
            snap = None

        return SDKVerificationResult(
            decision=decision,
            execution_plan=plan,
            lock_reason=env2.lock_reason,
            gate_latency_ms=env2.latency_ms,
            safe_cap_usd=env2.max_position_usd,
            audit_snapshot=snap,
            execution_mode="PAPER_ONLY",
            live_execution=False,
        )
