import unittest

from ui_workspace import (
    build_paper_signal_rows,
    build_workspace_kpis,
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
        self.assertEqual(signals[0]["execution_mode"], "PAPER_ONLY")
        self.assertEqual(signals[1]["execution_mode"], "BLOCKED (FAIL-CLOSED)")
        self.assertEqual(signals[2]["action"], "HOLD")

        kpis = build_workspace_kpis(rows, {"LIVE": 1, "LOCKED": 1, "STALE": 1})
        self.assertEqual(kpis["total_markets"], 3)
        self.assertEqual(kpis["actionable_paper"], 1)

    def test_render_trading_workspace_ui_headless_and_hook(self):
        called = []
        rows = [{"market": "CRYPTO", "status": "LIVE", "age_sec": 1.0}]
        out = render_trading_workspace_ui(
            rows,
            st_module=None,
            render_matrix_fn=lambda r, st_module=None: called.append(len(r)),
        )
        self.assertEqual(out["kpis"]["total_markets"], 1)
        self.assertEqual(called, [])


if __name__ == "__main__":
    unittest.main()
