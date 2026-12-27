import unittest
from src.ai_policy.rl_action_shield import shield_rl_agent_action

class TestRlActionShield(unittest.TestCase):
    def test_mdp_action_mask_across_s0_to_s3(self):
        # S0 allows BUY
        s0 = shield_rl_agent_action("BUY", "S0", 0.20, 0.15, 1.0)
        self.assertTrue(s0.allowed)
        self.assertEqual(s0.supervisory_penalty_signal, 0.0)

        # S1 masks aggressive ADD
        s1 = shield_rl_agent_action("ADD", "S1", 0.20, 0.15, 1.0)
        self.assertFalse(s1.allowed)
        self.assertEqual(s1.masked_action, "HOLD")

        # S2 and S3 mask BUY into REDUCE_ONLY
        for reg in ("S2", "S3"):
            res = shield_rl_agent_action("BUY", reg, 0.25, 0.10, 1.0)
            self.assertFalse(res.allowed)
            self.assertEqual(res.masked_action, "REDUCE_ONLY")
            self.assertLess(res.supervisory_penalty_signal, 0.0)

    def test_blocks_constraint_violations_and_emits_penalty(self):
        churn = shield_rl_agent_action("BUY", "S0", 0.20, 0.15, cancel_modify_rate=5.5)
        self.assertFalse(churn.allowed)
        self.assertIn("ABNORMAL_CANCEL_MODIFY_RATE", churn.reason)

        skew = shield_rl_agent_action("BUY", "S0", 0.20, 0.15, cancel_modify_rate=1.0, late_session_skew_ratio=0.85)
        self.assertFalse(skew.allowed)
        self.assertIn("LATE_SESSION_SKEW_BLOCK", skew.reason)

        breach = shield_rl_agent_action("BUY", "S0", 0.20, 0.15, cancel_modify_rate=1.0, band_or_margin_breach=True)
        self.assertFalse(breach.allowed)
        self.assertIn("BAND_OR_MARGIN", breach.reason)

if __name__ == "__main__":
    unittest.main()
