import unittest

from src.safety_gate.pre_patch_risk_predictor import predict_python_patch_risks


class TestPrePatchRiskPredictor(unittest.TestCase):
    def test_blocks_unbound_return_symbol_before_pytest(self):
        src = (
            "def certify_external_strategy():\n"
            "    return (True, cert_hash)\n"
        )
        report = predict_python_patch_risks(
            src,
            target="strategy_certifier.py",
            required_symbols_in_returns=[("certify_external_strategy", "cert_hash")],
        )
        self.assertFalse(report.safe_to_apply)
        self.assertFalse(report.affects_execution)
        self.assertTrue(any(f.code == "UNBOUND_RETURN_SYMBOL" and f.symbol == "cert_hash" for f in report.findings))

    def test_passes_clean_deterministic_patch(self):
        src = (
            "import hashlib\n"
            "def certify_external_strategy():\n"
            "    cert_hash = hashlib.sha256(b'ok').hexdigest()\n"
            "    return (True, cert_hash)\n"
        )
        report = predict_python_patch_risks(
            src,
            target="strategy_certifier.py",
            required_symbols_in_returns=[("certify_external_strategy", "cert_hash")],
        )
        self.assertTrue(report.safe_to_apply)
        self.assertEqual(report.findings, ())


if __name__ == "__main__":
    unittest.main()
