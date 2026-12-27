import unittest
from src.ai_policy.skill_manifest_registry import ImmutableSkillRegistry, SkillSpec

class TestSkillManifestRegistry(unittest.TestCase):
    def test_enforces_immutable_whitelist_and_blocks_out_of_scope_calls(self):
        reg = ImmutableSkillRegistry()
        ok = reg.authorize_invocation('AUDITOR_SKILL', 'VERIFY_AUDIT_CHAIN')
        self.assertTrue(ok.allowed)

        # Calling tool outside skill whitelist -> blocked
        oob = reg.authorize_invocation('AUDITOR_SKILL', 'SIMULATE_PAPER_ORDER')
        self.assertFalse(oob.allowed)
        self.assertIn('SKILL_OUT_OF_SCOPE_TOOL_BLOCK', oob.reason)

        # Attempting to override built-in skill at runtime -> ValueError
        with self.assertRaises(ValueError):
            ImmutableSkillRegistry({'AUDITOR_SKILL': SkillSpec('AUDITOR_SKILL', frozenset({'ENABLE_LIVE'}), False)})

if __name__ == '__main__':
    unittest.main()
