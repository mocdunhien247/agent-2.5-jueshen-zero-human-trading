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
from src.audit.post_quantum_merkle_vault import (
    PostQuantumMerkleAuditVault,
    PostQuantumMerkleReceipt,
)
from src.execution.adversarial_reflex_absorber import (
    ReflexAbsorptionPlan,
    compute_adversarial_reflex_plan,
)

@dataclass(frozen=True)
class UnifiedFrontierOutcome:
    approved: bool
    exchange_code: str
    symbol: str
    mirage_verdict: MirageShieldVerdict
    reflex_plan: ReflexAbsorptionPlan
    zk_proof: PolicyComplianceProof | None
    pq_merkle_receipt: PostQuantumMerkleReceipt | None
    blackbox_record: CounterfactualBlackBoxRecord | None
    active_uq_cap: float
    active_mirage_cap: float
    reason: str

class UnifiedFrontierDefenseOrchestrator:
    """Kiến trúc Phòng Thủ Tối Cao v8.0.0:
    1. Cross-Venue Adversarial Liquidity Mirage Shield
    2. Adversarial Reflexive Stealth Absorber
    3. Zero-Knowledge Policy Attestation + Post-Quantum SHA-512 Merkle Vault
    4. Counterfactual Self-Healing Black-Box
    """

    def __init__(self, vault_salt: str = "jueshen-zkp-sovereign-vault-2026") -> None:
        self.vault_salt = vault_salt
        self.blackbox = CounterfactualSelfHealingBlackBox()
        self.pq_vault = PostQuantumMerkleAuditVault(sovereign_pq_key=vault_salt)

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

        reflex = compute_adversarial_reflex_plan(
            mirage_score=mirage.mirage_score,
            uncertainty_uq=uncertainty_uq,
            active_mirage_cap=self.blackbox.active_mirage_cap,
            active_uq_cap=self.blackbox.active_uq_cap,
        )

        if not mirage.safe_to_execute or reflex.execution_mode == "HARD_VETO":
            block_reason = mirage.reason if not mirage.safe_to_execute else f"OOD_REGIME_DRIFT_BLOCKED|SELF_HEALED_CAP_VETO(mirage={mirage.mirage_score},uq={uncertainty_uq:.2f})"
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
                reflex_plan=reflex,
                zk_proof=None,
                pq_merkle_receipt=None,
                blackbox_record=bb_rec,
                active_uq_cap=self.blackbox.active_uq_cap,
                active_mirage_cap=self.blackbox.active_mirage_cap,
                reason=block_reason,
            )

        effective_notional = order_notional_usd * reflex.adjusted_qty_ratio
        claims = {
            "organic_liquidity_verified": True,
            "within_self_healed_uq_cap": True,
            "reflex_mode": reflex.execution_mode,
        }
        zk_proof = generate_zk_policy_attestation(
            exchange_code=exchange_code,
            public_order_id=public_order_id,
            secret_strategy_params=secret_strategy_params,
            secret_salt=self.vault_salt,
            invariant_checks_passed=claims,
        )
        pq_receipt = self.pq_vault.append_attested_order(
            order_id=public_order_id,
            exchange_code=exchange_code,
            zk_proof_id=zk_proof.proof_id,
            notional_usd=effective_notional,
        )
        return UnifiedFrontierOutcome(
            approved=True,
            exchange_code=exchange_code.upper(),
            symbol=symbol.upper(),
            mirage_verdict=mirage,
            reflex_plan=reflex,
            zk_proof=zk_proof,
            pq_merkle_receipt=pq_receipt,
            blackbox_record=None,
            active_uq_cap=self.blackbox.active_uq_cap,
            active_mirage_cap=self.blackbox.active_mirage_cap,
            reason=f"SOVEREIGN_v8_APPROVED({zk_proof.proof_id}|{reflex.execution_mode})",
        )
