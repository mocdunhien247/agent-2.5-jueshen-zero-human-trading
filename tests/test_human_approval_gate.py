import unittest
from src.ai_policy.human_approval_gate import HumanInTheLoopGate, compute_action_intent_hash, issue_single_use_approval_token

class TestHumanApprovalGate(unittest.TestCase):
    def test_single_use_ttl_intent_binding_and_live_block(self):
        gate = HumanInTheLoopGate(secret_salt='test-salt')
        now = 1_700_000_000_000.0
        ih = compute_action_intent_hash('PAPER_ORDER_SUBMIT', 'VN_HOSE:FPT:100')
        tok = issue_single_use_approval_token(ih, now + 60_000.0, 'test-salt')

        # 1. Live execution unconditionally rejected even with valid token
        live = gate.evaluate('PAPER_ORDER_SUBMIT', 'VN_HOSE:FPT:100', now, tok, request_live_execution=True)
        self.assertFalse(live.approved)
        self.assertFalse(live.live_execution)

        # 2. Wrong payload (intent mismatch) rejected
        wrong = gate.evaluate('PAPER_ORDER_SUBMIT', 'VN_HOSE:FPT:9999', now, tok)
        self.assertFalse(wrong.approved)
        self.assertIn('INTENT_HASH_TOKEN_MISMATCH', wrong.reason)

        # 3. Valid first use succeeds in PAPER_ONLY
        ok = gate.evaluate('PAPER_ORDER_SUBMIT', 'VN_HOSE:FPT:100', now, tok)
        self.assertTrue(ok.approved)
        self.assertEqual(ok.execution_mode, 'PAPER_ONLY')

        # 4. Replay of same token rejected
        rep = gate.evaluate('PAPER_ORDER_SUBMIT', 'VN_HOSE:FPT:100', now + 1000.0, tok)
        self.assertFalse(rep.approved)
        self.assertIn('REPLAY_APPROVAL_TOKEN_REJECTED', rep.reason)

        # 5. Expired token rejected
        tok2 = issue_single_use_approval_token(ih, now + 5_000.0, 'test-salt')
        exp = gate.evaluate('PAPER_ORDER_SUBMIT', 'VN_HOSE:FPT:100', now + 10_000.0, tok2)
        self.assertFalse(exp.approved)
        self.assertIn('EXPIRED_APPROVAL_TOKEN_REJECTED', exp.reason)

if __name__ == '__main__':
    unittest.main()
