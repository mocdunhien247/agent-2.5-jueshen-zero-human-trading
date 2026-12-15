import math
from dataclasses import dataclass
from src.safety_gate.pre_action_verifier import SafeActionEnvelope


@dataclass
class AIProposal:
    action: str          # "BUY", "SELL", "REDUCE_ONLY", "HOLD"
    size_usd: float
    uncertainty_uq: float


@dataclass
class ExecutedDecision:
    final_action: str
    final_size_usd: float
    status: str          # "APPROVED", "BLOCKED_PRE_ACTION", "BLOCKED_UNCERTAINTY", "NO_OP"
    reason: str


class ConstrainedJueshenAgent:
    """Projects raw AI proposals onto SafeActionEnvelope with fail-closed sanity checks."""

    def __init__(self, max_allowed_uq: float = 0.35):
        self.max_allowed_uq = max_allowed_uq

    def execute_within_envelope(
        self, proposal: AIProposal, envelope: SafeActionEnvelope
    ) -> ExecutedDecision:
        if (
            proposal.size_usd is None
            or not math.isfinite(proposal.size_usd)
            or proposal.size_usd < 0.0
            or proposal.uncertainty_uq is None
            or not math.isfinite(proposal.uncertainty_uq)
            or proposal.uncertainty_uq < 0.0
        ):
            return ExecutedDecision(
                final_action="HOLD",
                final_size_usd=0.0,
                status="BLOCKED_PRE_ACTION",
                reason="Corrupted AI proposal values (NaN/Inf/Negative)",
            )

        if proposal.action == "HOLD" or proposal.size_usd == 0.0:
            return ExecutedDecision(
                final_action="HOLD",
                final_size_usd=0.0,
                status="NO_OP",
                reason="AI chose HOLD",
            )

        # Allow emergency risk reduction (REDUCE_ONLY) even when new risk opening is locked
        if proposal.action == "REDUCE_ONLY" and "REDUCE_ONLY" in envelope.allowed_actions:
            return ExecutedDecision(
                final_action="REDUCE_ONLY",
                final_size_usd=round(proposal.size_usd, 2),
                status="APPROVED",
                reason=f"Emergency risk reduction permitted ({envelope.lock_reason})",
            )

        if proposal.action not in envelope.allowed_actions:
            return ExecutedDecision(
                final_action="HOLD",
                final_size_usd=0.0,
                status="BLOCKED_PRE_ACTION",
                reason=f"Action '{proposal.action}' forbidden by envelope ({envelope.lock_reason})",
            )

        if proposal.uncertainty_uq > self.max_allowed_uq:
            return ExecutedDecision(
                final_action="HOLD",
                final_size_usd=0.0,
                status="BLOCKED_UNCERTAINTY",
                reason=f"Epistemic UQ {proposal.uncertainty_uq:.2f} > limit {self.max_allowed_uq:.2f}",
            )

        bounded_size = min(proposal.size_usd, envelope.max_position_usd)
        if bounded_size <= 0.0:
            return ExecutedDecision(
                final_action="HOLD",
                final_size_usd=0.0,
                status="BLOCKED_PRE_ACTION",
                reason=f"Zero safe capacity ({envelope.lock_reason})",
            )

        return ExecutedDecision(
            final_action=proposal.action,
            final_size_usd=round(bounded_size, 2),
            status="APPROVED",
            reason=f"Verified within envelope ({envelope.lock_reason})",
        )
