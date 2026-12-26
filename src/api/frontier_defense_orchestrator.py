from __future__ import annotations
from dataclasses import dataclass
from src.audit.zk_policy_attestation import (
    PolicyComplianceProof,
    generate_zk_policy_attestation,
)
from src.safety_gate.liquidity_mirage_shield import (
    MirageShieldVerdict,
    detect_cross_venue_liquidity_mirage,
)
from src.audit.counterfactual_self_healing_box import (
    CounterfactualBlackBoxRecord,
    CounterfactualSelfHealingBlackBox,
)

@dataclass(frozen=True)
class UnifiedFrontierOutcome:
    approved: bool
    exchange_code: str
    symbol: str
    mirage_verdict: MirageShieldVerdict
    zk_proof: PolicyComplianceProof | None
    blackbox_record: CounterfactualBlackBoxRecord | None
    active_uq_cap: float
    active_mirage_cap: float
    reason: str

class UnifiedFrontierDefenseOrchestrator:
    """Hợp nhất khép kín 3 công nghệ tiên phong:
    1. Cross-Venue Adversarial Liquidity Mirage Shield
    2. Zero-Knowledge Cryptographic Policy Attestation
    3. Counterfactual Self-Healing Black-Box
    """

    def __init__(self, vault_salt: str = "jueshen-zkp-sovereign-vault-2026") -> None:
        self.vault_salt = vault_salt
        self.blackbox = CounterfactualSelfHealingBlackBox()

    def process_order_through_frontier_shield(
        self,
        exchange_code: str,
        symbol: str,
        public_order_id: str,
        order_notional_usd: float,
        secret_strategy_params: dict,
        spot_price_jump_pct: float,
        perp_or_futures_jump_pct: float,
        order_cancel_rate_pct: float,
        real_executed_volume_ratio: float,
        uncertainty_uq: float = 0.16,
    ) -> UnifiedFrontierOutcome:
        mirage = detect_cross_venue_liquidity_mirage(
            spot_price_jump_pct=spot_price_jump_pct,
            perp_or_futures_jump_pct=perp_or_futures_jump_pct,
            order_cancel_rate_pct=order_cancel_rate_pct,
            real_executed_volume_ratio=real_executed_volume_ratio,
        )

        # Kiểm tra cả ngưỡng động đã tự chữa lành của Hộp Đen
        if not mirage.safe_to_execute or mirage.mirage_score >= self.blackbox.active_mirage_cap:
            block_reason = mirage.reason if not mirage.safe_to_execute else f"SELF_HEALED_MIRAGE_CAP({mirage.mirage_score}>={self.blackbox.active_mirage_cap})"
            bb_rec = self.blackbox.record_blocked_attack_and_self_heal(
                exchange_code=exchange_code,
                symbol=symbol,
                blocked_reason=block_reason,
                order_notional_usd=order_notional_usd,
                adverse_move_pct=max(1.5, mirage.cross_venue_divergence_pct * 2.5),
            )
            return UnifiedFrontierOutcome(
                approved=False,
                exchange_code=exchange_code.upper(),
                symbol=symbol.upper(),
                mirage_verdict=mirage,
                zk_proof=None,
                blackbox_record=bb_rec,
                active_uq_cap=self.blackbox.active_uq_cap,
                active_mirage_cap=self.blackbox.active_mirage_cap,
                reason=block_reason,
            )

        if uncertainty_uq > self.blackbox.active_uq_cap:
            block_reason = f"SELF_HEALED_OOD_UQ_BLOCKED({uncertainty_uq:.2f}>{self.blackbox.active_uq_cap:.2f})"
            bb_rec = self.blackbox.record_blocked_attack_and_self_heal(
                exchange_code=exchange_code,
                symbol=symbol,
                blocked_reason=block_reason,
                order_notional_usd=order_notional_usd,
                adverse_move_pct=3.2,
            )
            return UnifiedFrontierOutcome(
                approved=False,
                exchange_code=exchange_code.upper(),
                symbol=symbol.upper(),
                mirage_verdict=mirage,
                zk_proof=None,
                blackbox_record=bb_rec,
                active_uq_cap=self.blackbox.active_uq_cap,
                active_mirage_cap=self.blackbox.active_mirage_cap,
                reason=block_reason,
            )

        claims = {
            "organic_liquidity_verified": True,
            "within_self_healed_uq_cap": True,
            "zero_order_spamming": True,
        }
        zk_proof = generate_zk_policy_attestation(
            exchange_code=exchange_code,
            public_order_id=public_order_id,
            secret_strategy_params=secret_strategy_params,
            secret_salt=self.vault_salt,
            invariant_checks_passed=claims,
        )
        return UnifiedFrontierOutcome(
            approved=True,
            exchange_code=exchange_code.upper(),
            symbol=symbol.upper(),
            mirage_verdict=mirage,
            zk_proof=zk_proof,
            blackbox_record=None,
            active_uq_cap=self.blackbox.active_uq_cap,
            active_mirage_cap=self.blackbox.active_mirage_cap,
            reason=f"FRONTIER_APPROVED_ZKP_ISSUED({zk_proof.proof_id})",
        )
