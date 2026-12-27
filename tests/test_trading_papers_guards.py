import unittest
from src.ai_policy.adversarial_debate_gate import evaluate_adversarial_agent_quorum
from src.audit.reasoning_consistency_guard import verify_reasoning_action_consistency

class TestTradingPapersGuards(unittest.TestCase):
    def test_adversarial_debate_gate_enforces_bear_critic_veto(self):
        # Even with 0.95 bull conviction, bear veto >= 0.65 blocks the order
        vetoed = evaluate_adversarial_agent_quorum("BUY", bull_conviction=0.95, bear_risk_veto_score=0.70)
        self.assertFalse(vetoed.approved)
        self.assertIn("BEAR_RISK_CRITIC_HARD_VETO", vetoed.reason)

        # Strong bull consensus with low bear objection -> approved
        approved = evaluate_adversarial_agent_quorum("BUY", bull_conviction=0.85, bear_risk_veto_score=0.20)
        self.assertTrue(approved.approved)
        self.assertGreater(approved.position_scale, 0.8)

    def test_reasoning_consistency_blocks_contradictory_llm_trace(self):
        bad = verify_reasoning_action_consistency(
            "BUY",
            "Market shows extreme volatility and drawdown breach warning, recommend reduce exposure immediately."
        )
        self.assertFalse(bad.consistent)
        self.assertIn("REASONING_ACTION_CONTRADICTION", bad.reason)

        good = verify_reasoning_action_consistency(
            "BUY",
            "Order flow is balanced within S0 nominal bounds and basis spread is stable."
        )
        self.assertTrue(good.consistent)

if __name__ == "__main__":
    unittest.main()
