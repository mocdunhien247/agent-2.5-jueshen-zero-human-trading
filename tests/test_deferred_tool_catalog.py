import unittest
from src.ai_policy.deferred_tool_catalog import SessionToolDiscoveryLedger

class TestDeferredToolCatalog(unittest.TestCase):
    def test_session_scoped_discovery_blocks_unverified_and_s2_escalation(self):
        ledger = SessionToolDiscoveryLedger(session_id='sess-001')
        # Cannot call deferred tool before genuine session discovery
        unverified = ledger.authorize_call('SIMULATE_PAPER_ORDER', 'DIRECT_LLM', 'S0')
        self.assertFalse(unverified.allowed)
        self.assertIn('UNVERIFIED_SESSION_DISCOVERY_BLOCK', unverified.reason)

        # Discover in S0 -> succeeds
        found = ledger.discover('paper order', current_regime='S0')
        self.assertIn('SIMULATE_PAPER_ORDER', found)
        ok = ledger.authorize_call('SIMULATE_PAPER_ORDER', 'DIRECT_LLM', 'S0')
        self.assertTrue(ok.allowed)
        self.assertEqual(ok.execution_mode, 'PAPER_ONLY')

        # Regime escalates to S2 -> previously discovered deferred tool automatically locked
        s2_lock = ledger.authorize_call('SIMULATE_PAPER_ORDER', 'DIRECT_LLM', 'S2')
        self.assertFalse(s2_lock.allowed)
        self.assertIn('DEFERRED_TOOL_LOCKED_IN_REGIME', s2_lock.reason)

    def test_enforces_allowed_callers_between_direct_llm_and_sandbox(self):
        ledger = SessionToolDiscoveryLedger(session_id='sess-002')
        ledger.discover('19 exchanges', current_regime='S0')
        wrong = ledger.authorize_call('BATCH_SCAN_19_VENUES', 'DIRECT_LLM', 'S0')
        self.assertFalse(wrong.allowed)
        right = ledger.authorize_call('BATCH_SCAN_19_VENUES', 'PROGRAMMATIC_SANDBOX', 'S0')
        self.assertTrue(right.allowed)

if __name__ == '__main__':
    unittest.main()
