from __future__ import annotations

import hashlib
import json
import unittest

from src.audit.council_verifier import (
    build_demo_snapshot,
    build_regime_diff,
    verify_local_audit_chain,
)


def _make_entry(idx: int, prev_hash: str, event: str) -> dict:
    payload = json.dumps(
        {
            "index": idx,
            "prev_hash": prev_hash,
            "event": event,
            "mode": "PAPER_ONLY",
            "live_execution": False,
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    digest = hashlib.sha256(payload).hexdigest()
    return {"index": idx, "prev_hash": prev_hash, "event": event, "hash": digest}


class TestV101CouncilVerifier(unittest.TestCase):
    def test_empty_chain_is_fail_closed(self) -> None:
        res = verify_local_audit_chain([])
        self.assertEqual(res.status, "EMPTY")

    def test_chain_detects_tamper(self) -> None:
        e0 = _make_entry(0, "GENESIS", "BOOT")
        e1 = _make_entry(1, e0["hash"], "HEDGE_S2")
        e1["event"] = "TAMPERED"
        res = verify_local_audit_chain([e0, e1])
        self.assertEqual(res.status, "TAMPERED")

    def test_regime_diff_s0_zero_saved_and_live_false(self) -> None:
        rows = build_regime_diff(1_000_000_000.0)
        by_reg = {r["regime"]: r for r in rows}
        self.assertEqual(by_reg["S0"]["hedge_ratio"], 0.0)
        self.assertEqual(by_reg["S0"]["saved_vnd"], 0.0)
        self.assertGreater(by_reg["S2"]["saved_vnd"], 0.0)
        self.assertTrue(all(r["live_execution"] is False for r in rows))

    def test_snapshot_locks_on_stale_or_ood(self) -> None:
        chain = verify_local_audit_chain([_make_entry(0, "GENESIS", "BOOT")])
        rows = build_regime_diff(1_000_000_000.0)
        snap = build_demo_snapshot(
            tag="v100.0.0-council",
            commit="5d2dc6b",
            regime="S0",
            uncertainty_uq=0.40,
            feed_age_ms=100,
            regime_rows=rows,
            chain_result=chain,
        )
        self.assertFalse(snap["live_execution"])
        self.assertTrue(snap["trading_locked"])


if __name__ == "__main__":
    unittest.main()
