import unittest
from src.audit.zk_policy_attestation import (
    generate_zk_policy_attestation,
    verify_zk_policy_attestation,
)
from src.safety_gate.liquidity_mirage_shield import detect_cross_venue_liquidity_mirage

class TestFrontierInnovations(unittest.TestCase):
    def test_zk_policy_attestation_proves_compliance_without_exposing_alpha(self):
        claims = {"within_nav_cap": True, "no_hft_spam": True, "within_price_band": True}
        secret_alpha = {"signal_weights": [0.73, -0.41], "entry_threshold_bps": 14.5}
        proof = generate_zk_policy_attestation(
            exchange_code="US_EQUITIES",
            public_order_id="ORD-998811",
            secret_strategy_params=secret_alpha,
            secret_salt="institutional-vault-key-2026",
            invariant_checks_passed=claims,
        )
        self.assertFalse(proof.strategy_secret_exposed)
        self.assertNotIn("0.73", proof.invariant_claims_hash)
        self.assertTrue(
            verify_zk_policy_attestation(
                proof, "US_EQUITIES", "ORD-998811", claims, "institutional-vault-key-2026"
            )
        )
        # Chống giả mạo tuyên bố tuân thủ
        tampered = {"within_nav_cap": False, "no_hft_spam": True, "within_price_band": True}
        self.assertFalse(
            verify_zk_policy_attestation(
                proof, "US_EQUITIES", "ORD-998811", tampered, "institutional-vault-key-2026"
            )
        )

    def test_cross_venue_liquidity_mirage_shield_blocks_ai_spoofing_trap(self):
        # Phái sinh giật +1.6% trong khi cơ sở đứng im +0.1%, tỷ lệ hủy lệnh 92%, khớp thực chỉ 8%
        trap = detect_cross_venue_liquidity_mirage(
            spot_price_jump_pct=0.10,
            perp_or_futures_jump_pct=1.60,
            order_cancel_rate_pct=92.0,
            real_executed_volume_ratio=0.08,
        )
        self.assertFalse(trap.safe_to_execute)
        self.assertIn("ADVERSARIAL_LIQUIDITY_MIRAGE_BLOCKED", trap.reason)

        organic = detect_cross_venue_liquidity_mirage(
            spot_price_jump_pct=0.45,
            perp_or_futures_jump_pct=0.50,
            order_cancel_rate_pct=28.0,
            real_executed_volume_ratio=0.72,
        )
        self.assertTrue(organic.safe_to_execute)

if __name__ == "__main__":
    unittest.main()
