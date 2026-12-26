import unittest
from src.safety_gate.jurisdiction_guard import validate_jurisdiction_compliance

class TestJurisdictionGuard(unittest.TestCase):
    def test_vn_hose_vsd_allows_vn30f_and_blocks_cfd(self):
        ok_fut, _ = validate_jurisdiction_compliance("VN_HOSE_VSD", "SHORT_VN30F", "VN30F1M")
        self.assertTrue(ok_fut)
        ok_cfd, reason = validate_jurisdiction_compliance("VN_HOSE_VSD", "BUY", "CFD_FOREX")
        self.assertFalse(ok_cfd)
        self.assertIn("JURISDICTION_BLOCKED_INSTRUMENT", reason)

    def test_us_sec_cash_blocks_retail_cfd_and_short(self):
        ok_buy, _ = validate_jurisdiction_compliance("US_SEC_CASH", "BUY", "US_FRACTIONAL")
        self.assertTrue(ok_buy)
        ok_short, _ = validate_jurisdiction_compliance("US_SEC_CASH", "SHORT_VN30F", "US_FRACTIONAL")
        self.assertFalse(ok_short)

if __name__ == "__main__":
    unittest.main()
