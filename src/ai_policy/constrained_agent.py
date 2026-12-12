from dataclasses import dataclass
from src.safety_gate.pre_action_verifier import SafeActionEnvelope


@dataclass
class AIProposal:
    action: str
    size_usd: float
    uncertainty_uq: float


@dataclass
class ExecutedDecision:
    final_action: str
    final_size_usd: float
    status: str
    reason: str


class ConstrainedJueshenAgent:
    """AI policy bounded strictly inside the pre-authorized SafeActionEnvelope."""

    def __init__(self, max_allowed_uq: float = 0.35):
        self.max_allowed_uq = max_allowed_uq

    def execute_within_envelope(
        self, proposal: AIProposal, envelope: SafeActionEnvelope
    ) -> ExecutedDecision:
        # 1. Pre-emptive Action-Space Masking check
        if proposal.action not in envelope.allowed_actions:
            return ExecutedDecision(
                final_action="HOLD",
                final_size_usd=0.0,
                status="BLOCKED_PRE_ACTION",
                reason=f"Action '{proposal.action}' forbidden by envelope ({envelope.lock_reason})",
            )

        # 2. Final Deterministic Gate: Uncertainty Quantification (UQ) check
        if proposal.uncertainty_uq > self.max_allowed_uq:
            return ExecutedDecision(
                final_action="HOLD",
                final_size_usd=0.0,
                status="BLOCKED_HIGH_UQ",
                reason=f"UQ {proposal.uncertainty_uq:.2f} > limit {self.max_allowed_uq:.2f}",
            )

        # 3. Clamp size strictly to SafeActionEnvelope cap
        bounded_size = min(proposal.size_usd, envelope.max_position_usd)
        if bounded_size <= 0.0 and proposal.action in ("BUY", "SELL"):
            return ExecutedDecision(
                final_action="HOLD",
                final_size_usd=0.0,
                status="CLAMPED_ZERO_CAP",
                reason=f"Position cap is $0 under {envelope.lock_reason}",
            )

        return ExecutedDecision(
            final_action=proposal.action,
            final_size_usd=round(bounded_size, 2),
            status="APPROVED",
            reason=f"Verified within envelope ({envelope.lock_reason})",
        )
