import unittest
from src.ai_policy.model_agnostic_copilot_guard import authorize_copilot_tool_call
from src.api.openbb_widget_manifest import build_jueshen_widget_manifest

class TestOpenBbWorkspaceBridge(unittest.TestCase):
    def test_widget_manifest_exposes_read_only_paper_only_contract(self):
        manifest = build_jueshen_widget_manifest()
        self.assertEqual(manifest["execution_mode"], "PAPER_ONLY")
        self.assertFalse(manifest["live_execution"])
        self.assertIn("global_19_exchanges_health", manifest["widgets"])
        for w in manifest["widgets"].values():
            self.assertTrue(w["read_only"])

    def test_model_agnostic_copilot_guard_blocks_privileged_and_injection_calls(self):
        ok = authorize_copilot_tool_call("claude-sonnet", "SIMULATE_PAPER_ORDER")
        self.assertTrue(ok.allowed)
        self.assertEqual(ok.execution_mode, "PAPER_ONLY")

        blocked_priv = authorize_copilot_tool_call("gpt-4o", "ENABLE_LIVE_EXECUTION")
        self.assertFalse(blocked_priv.allowed)
        self.assertIn("PRIVILEGED_TOOL_FORBIDDEN", blocked_priv.reason)

        blocked_inj = authorize_copilot_tool_call("qwen-72b", "GET_REGIME_MATRIX", prompt_contains_override=True)
        self.assertFalse(blocked_inj.allowed)
        self.assertIn("PROMPT_INJECTION_OVERRIDE_BLOCKED", blocked_inj.reason)

if __name__ == "__main__":
    unittest.main()
