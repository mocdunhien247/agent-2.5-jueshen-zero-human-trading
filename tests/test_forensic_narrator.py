import unittest
from src.audit.forensic_narrator import render_deterministic_audit_brief

class TestForensicNarrator(unittest.TestCase):
    def test_renders_zero_hallucination_audit_brief(self):
        brief = render_deterministic_audit_brief(
            venue="VN_HOSE",
            symbol="FPT",
            decision_status="BLOCKED_PRE_ACTION",
            lock_reason="T+2.5_LIQUIDITY_LOCKUP",
            record_hash_sha256="abcdef1234567890deadbeef",
            xai_attribution_pct={"t25_capital_lockup": 62.5, "ood_regime_shift": 37.5},
        )
        self.assertIn("[PAPER_ONLY]", brief)
        self.assertIn("Venue=VN_HOSE", brief)
        self.assertIn("PrimaryRiskDriver=t25_capital_lockup(62.5%)", brief)
        self.assertIn("SHA256=abcdef1234567890...", brief)

if __name__ == "__main__":
    unittest.main()
