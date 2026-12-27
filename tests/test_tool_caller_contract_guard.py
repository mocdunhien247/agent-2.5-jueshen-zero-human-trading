import unittest
from src.ai_policy.tool_caller_contract_guard import validate_tool_input_conventions

class TestToolCallerContractGuard(unittest.TestCase):
    def test_enforces_usr_id_convention_valid_venue_and_paper_only(self):
        bad_id = validate_tool_input_conventions('admin123', 'VN_HOSE', 100.0)
        self.assertFalse(bad_id.valid)
        self.assertIn('INVALID_OPERATOR_ID_CONVENTION', bad_id.reason)

        bad_mode = validate_tool_input_conventions('USR-12345', 'VN_HOSE', 100.0, 'LIVE')
        self.assertFalse(bad_mode.valid)
        self.assertFalse(bad_mode.live_execution)

        bad_ex = validate_tool_input_conventions('USR-12345', 'FAKE_EX', 100.0)
        self.assertFalse(bad_ex.valid)

        ok = validate_tool_input_conventions('USR-12345', 'VN_HOSE', 100.0, 'PAPER_ONLY')
        self.assertTrue(ok.valid)

if __name__ == '__main__':
    unittest.main()
