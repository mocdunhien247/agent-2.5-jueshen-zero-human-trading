from src.market_physics.market_spec import MarketSpec
from src.safety_gate.pre_action_verifier import PreActionGate, MarketTelemetry
from src.safety_gate.contagion_guard import ContagionGuard, PortfolioRiskState
from src.ai_policy.constrained_agent import ConstrainedJueshenAgent, AIProposal, ExecutedDecision


class JueshenSafetySDK:
    """Plug-and-play middleware SDK (< 3 ms) for external trading bots."""

    def __init__(self, max_allowed_uq: float = 0.35):
        self.gate = PreActionGate()
        self.contagion = ContagionGuard()
        self.agent = ConstrainedJueshenAgent(max_allowed_uq=max_allowed_uq)

    def verify_order(
        self,
        spec: MarketSpec,
        telemetry: MarketTelemetry,
        portfolio: PortfolioRiskState,
        proposal: AIProposal,
    ) -> ExecutedDecision:
        env1 = self.gate.verify_and_bound(telemetry, spec)
        env2 = self.contagion.enforce_portfolio_bounds(env1, portfolio)
        return self.agent.execute_within_envelope(proposal, env2)
