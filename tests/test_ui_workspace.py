import os
os.environ['JUESHEN_SKIP_INTRO'] = '1'
import unittest

from ui_workspace import (
    build_local_series,
    build_paper_signal_rows,
    build_sample_paper_rows,
    build_session_summary_csv,
    build_workspace_kpis,
    filter_rows_by_status,
    render_trading_workspace_ui,
)


class TestUiWorkspace(unittest.TestCase):
    def test_fail_closed_signals_and_kpis(self):
        rows = [
            {"market": "CRYPTO", "status": "LIVE", "age_sec": 2.0},
            {"market": "VN", "status": "LOCKED", "age_sec": None},
            {"market": "US", "status": "STALE", "age_sec": 999.0},
        ]
        signals = build_paper_signal_rows(rows)
        self.assertEqual(signals[0]["mode"], "PAPER_ONLY")
        self.assertEqual(signals[1]["mode"], "LOCKED")
        self.assertEqual(signals[2]["action"], "HOLD")

        kpis = build_workspace_kpis(rows, {"LIVE": 1, "LOCKED": 1, "STALE": 1})
        self.assertEqual(kpis["total_markets"], 3)
        self.assertEqual(kpis["locked_or_stale"], 2)

    def test_sample_paper_fixture_and_local_series(self):
        base_rows = [{"market": "VN", "status": "LOCKED", "age_sec": None}]
        out_default = render_trading_workspace_ui(base_rows, st_module=None, include_sample_paper=False)
        self.assertEqual(out_default["kpis"]["total_markets"], 1)

        out_sample = render_trading_workspace_ui(base_rows, st_module=None, include_sample_paper=True)
        self.assertEqual(out_sample["kpis"]["total_markets"], 3)
        self.assertEqual(out_sample["kpis"]["actionable_paper"], 2)

        sample = build_sample_paper_rows()
        series = build_local_series(sample)
        self.assertEqual(len(series), 2)
        self.assertGreater(series[1]["index"], series[0]["index"])

    def test_status_filter_and_csv_export(self):
        rows = [
            {"market": "VN", "status": "LOCKED", "age_sec": None},
            {"market": "CRYPTO", "status": "PAPER", "age_sec": 2.0},
        ]
        locked = filter_rows_by_status(rows, "LOCKED")
        self.assertEqual(len(locked), 1)
        self.assertEqual(locked[0]["market"], "VN")

        out = render_trading_workspace_ui(
            rows,
            st_module=None,
            status_filter="PAPER",
            logs=["local run ok"],
        )
        self.assertEqual(out["kpis"]["total_markets"], 1)
        csv_text = build_session_summary_csv(out["signals"], out["logs"])
        self.assertIn("CRYPTO", csv_text)
        self.assertIn("local run ok", csv_text)


if __name__ == "__main__":
    unittest.main()


class TestAppWorkspaceSmoke(unittest.TestCase):
    def test_app_py_headless_contract(self):
        import importlib.util
        from pathlib import Path

        app_path = Path("app.py")
        self.assertTrue(app_path.exists(), "app.py must exist")
        spec = importlib.util.spec_from_file_location("jueshen_app_smoke", app_path)
        self.assertIsNotNone(spec)
        source = app_path.read_text(encoding="utf-8")
        self.assertIn("render_cyber_showcase", source)

    def test_fail_closed_counts_snapshot(self):
        rows = [
            {"market": "VN", "status": "LOCKED", "age_sec": None},
            {"market": "US", "status": "STALE", "age_sec": 999.0},
            {"market": "CRYPTO", "status": "PAPER", "age_sec": 2.0},
        ]
        out = render_trading_workspace_ui(rows, st_module=None)
        self.assertEqual(out["fail_closed_counts"], {"blocked": 2, "hold": 2})

    def test_app_status_filter_contract(self):
        from pathlib import Path

        source = Path("app.py").read_text(encoding="utf-8")
        self.assertIn("render_cyber_showcase", source)
        self.assertTrue(
            all(k in source for k in ("ALL", "LIVE", "PAPER", "LOCKED", "STALE"))
            or "STATUS_FILTERS" in source
        )
