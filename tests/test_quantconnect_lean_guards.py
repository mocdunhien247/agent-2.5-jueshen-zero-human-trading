import unittest
from src.risk.buying_power_margin_guard import evaluate_lean_buying_power_and_margin
from src.audit.framework_pipeline_guard import verify_lean_framework_pipeline_trace

class TestQuantConnectLeanGuards(unittest.TestCase):
    def test_buying_power_guard_enforces_free_margin_buffer(self):
        breach = evaluate_lean_buying_power_and_margin(100_000.0, 75_000.0, 15_000.0, 500.0, min_free_margin_buffer_pct=15.0)
        self.assertFalse(breach.approved)
        self.assertIn('MARGIN_BUFFER_BREACH', breach.reason)
        ok = evaluate_lean_buying_power_and_margin(100_000.0, 50_000.0, 20_000.0, 200.0, min_free_margin_buffer_pct=15.0)
        self.assertTrue(ok.approved)

    def test_framework_pipeline_blocks_alpha_to_execution_bypass(self):
        bypassed = verify_lean_framework_pipeline_trace(('ALPHA_INSIGHT', 'EXECUTION_PLAN'))
        self.assertFalse(bypassed.valid)
        self.assertIn('RISK_OVERLAY', bypassed.missing_stages)
        valid = verify_lean_framework_pipeline_trace(('ALPHA_INSIGHT', 'PORTFOLIO_TARGET', 'RISK_OVERLAY', 'EXECUTION_PLAN'))
        self.assertTrue(valid.valid)

if __name__ == '__main__':
    unittest.main()
