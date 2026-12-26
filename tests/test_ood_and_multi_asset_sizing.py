import math
import unittest
from src.ui.cyber_layout import _jueshen_ood_and_sizing
from src.ui.demo_consistency import build_stress_table

class TestOodAndMultiAssetSizing(unittest.TestCase):
    def test_uq_boundary_035_vs_03501(self):
        at_bound = _jueshen_ood_and_sizing(0.35, 1_000_000_000, 120_000, asset_class="VN30_STOCK")
        self.assertFalse(at_bound["ood_alert"])
        self.assertGreater(at_bound["max_qty"], 0)
        over_bound = _jueshen_ood_and_sizing(0.3501, 1_000_000_000, 120_000, asset_class="VN30_STOCK")
        self.assertTrue(over_bound["ood_alert"])
        self.assertEqual(over_bound["max_qty"], 0)
        self.assertEqual(over_bound["even_lot_qty"], 0)
        self.assertEqual(over_bound["odd_lot_qty"], 0)

    def test_nan_and_none_inputs_fail_safe(self):
        for bad_uq in (None, float("nan"), -0.5):
            res = _jueshen_ood_and_sizing(bad_uq, 1_000_000_000, 120_000, asset_class="VN30_STOCK")
            self.assertIsInstance(res["max_qty"], (int, float))
            self.assertFalse(math.isnan(res["uncertainty_uq"]))
        zero_nav = _jueshen_ood_and_sizing(0.15, None, 120_000, asset_class="VN30_STOCK")
        self.assertEqual(zero_nav["max_qty"], 0)

    def test_hose_vn30_even_and_odd_lot_split(self):
        res = _jueshen_ood_and_sizing(0.18, 1_000_000_000, 120_000, stop_loss_pct=0.02, risk_pct=0.01, asset_class="VN30_STOCK")
        self.assertEqual(res["even_lot_qty"], 4100)
        self.assertEqual(res["odd_lot_qty"], 4166)
        self.assertEqual(res["even_lot_qty"] % 100, 0)

    def test_synced_stress_rows_consistency(self):
        s0 = build_stress_table(1_000_000_000, hedge_ratio=0.0)
        self.assertTrue(all(r.saved_vnd == 0.0 and r.hedged_vnd == r.unhedged_vnd for r in s0))
        s2 = build_stress_table(1_000_000_000, hedge_ratio=0.85)
        for r in s2:
            self.assertGreater(r.saved_vnd, 0.0)
            self.assertAlmostEqual(r.hedged_vnd - r.unhedged_vnd, r.saved_vnd, places=0)

if __name__ == "__main__":
    unittest.main()
