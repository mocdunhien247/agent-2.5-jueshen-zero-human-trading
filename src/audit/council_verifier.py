from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ChainCheckResult:
    status: str  # "INTACT" | "TAMPERED" | "EMPTY"
    checked_entries: int
    root_digest: str
    reason: str


def verify_local_audit_chain(entries: list[dict[str, Any]]) -> ChainCheckResult:
    """Kiểm tra chuỗi SHA-256 cục bộ (fail-closed nếu thiếu/sai hash hoặc gap index)."""
    if not entries:
        return ChainCheckResult("EMPTY", 0, "", "No local audit entries; fail-closed")

    prev_hash = "GENESIS"
    for idx, entry in enumerate(entries):
        if entry.get("index") != idx:
            return ChainCheckResult("TAMPERED", idx, "", f"Index gap at {idx}")
        if entry.get("prev_hash") != prev_hash:
            return ChainCheckResult("TAMPERED", idx, "", f"Prev-hash mismatch at {idx}")
        payload = json.dumps(
            {
                "index": idx,
                "prev_hash": prev_hash,
                "event": entry.get("event", ""),
                "mode": "PAPER_ONLY",
                "live_execution": False,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        expected = hashlib.sha256(payload).hexdigest()
        if entry.get("hash") != expected:
            return ChainCheckResult("TAMPERED", idx, "", f"Hash mismatch at {idx}")
        prev_hash = expected

    return ChainCheckResult("INTACT", len(entries), prev_hash, "SHA-256 chain intact")


def build_regime_diff(spot_value_vnd: float, h_star_s2: float = 0.5, h_star_s3: float = 0.85) -> list[dict[str, Any]]:
    """So sánh S0 vs S2 vs S3 đồng bộ (S0 luôn hedge=0, saved=0)."""
    spot = max(0.0, float(spot_value_vnd or 0.0))
    configs = [
        ("S0", 0.0, 0.175, "OPEN_PAPER_GUARDED"),
        ("S2", max(0.0, min(1.0, float(h_star_s2))), 0.210, "HEDGE_LOCKED_PAPER"),
        ("S3", max(0.0, min(1.0, float(h_star_s3))), 0.250, "FAIL_CLOSED_HALT"),
    ]
    rows: list[dict[str, Any]] = []
    for regime, h, margin, verdict in configs:
        saved = 0.0 if regime == "S0" else spot * h * 0.12
        rows.append(
            {
                "regime": regime,
                "hedge_ratio": 0.0 if regime == "S0" else h,
                "saved_vnd": round(saved, 2),
                "vsd_margin": margin,
                "bft_verdict": verdict,
                "live_execution": False,
            }
        )
    return rows


def build_demo_snapshot(
    *,
    tag: str,
    commit: str,
    regime: str,
    uncertainty_uq: float,
    feed_age_ms: int,
    regime_rows: list[dict[str, Any]],
    chain_result: ChainCheckResult,
) -> dict[str, Any]:
    """Đóng gói snapshot xuất 1-click (không chứa secret/API key)."""
    stale_locked = feed_age_ms > 2000
    ood_locked = uncertainty_uq > 0.35
    return {
        "mode": "PAPER_ONLY",
        "fail_closed": True,
        "live_execution": False,
        "tag": tag,
        "commit": commit,
        "active_regime": regime,
        "uncertainty_uq": round(float(uncertainty_uq), 4),
        "feed_age_ms": int(feed_age_ms),
        "trading_locked": bool(stale_locked or ood_locked or regime == "S3"),
        "regime_diff": regime_rows,
        "audit_chain": {
            "status": chain_result.status,
            "checked_entries": chain_result.checked_entries,
            "root_digest": chain_result.root_digest,
            "reason": chain_result.reason,
        },
    }
