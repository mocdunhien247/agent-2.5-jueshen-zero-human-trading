from __future__ import annotations

import hashlib
import json
import math
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Optional


class ExecutionMode(str, Enum):
    PAPER_ONLY = "PAPER_ONLY"
    LIVE_PROXY_TARGET = "LIVE_PROXY_TARGET"


class OddLotPolicy(str, Enum):
    ROUND_DOWN_EVEN_LOT = "ROUND_DOWN_EVEN_LOT"
    REJECT_ODD_LOT = "REJECT_ODD_LOT"
    SPLIT_EXPLICIT = "SPLIT_EXPLICIT"


@dataclass(frozen=True)
class GateVerdict:
    approved: bool
    reason: str
    payload: Dict[str, Any]


def validate_runtime_invariants(
    *,
    mode: ExecutionMode,
    live_execution: bool,
    fail_closed: bool,
) -> GateVerdict:
    """Bất biến báo cáo: live_execution PHẢI là False, fail_closed PHẢI là True."""
    if not fail_closed:
        return GateVerdict(False, "FAIL_CLOSED_REQUIRED", {"live_execution": live_execution})
    if live_execution:
        return GateVerdict(False, "LIVE_EXECUTION_FORBIDDEN", {"mode": mode.value})
    return GateVerdict(True, "OK", {"mode": mode.value, "live_execution": False})


def plan_hose_order(
    quantity: int,
    *,
    board_lot: int = 100,
    policy: OddLotPolicy = OddLotPolicy.ROUND_DOWN_EVEN_LOT,
) -> GateVerdict:
    """Xử lý lô HOSE an toàn: mặc định làm tròn lô chẵn để tránh kẹt lô lẻ."""
    if quantity <= 0 or board_lot <= 0:
        return GateVerdict(False, "INVALID_QUANTITY", {"quantity": quantity})

    even_qty = (quantity // board_lot) * board_lot
    odd_qty = quantity % board_lot

    if odd_qty == 0:
        return GateVerdict(True, "OK_EVEN_LOT", {"even_qty": even_qty, "odd_qty": 0})

    if policy == OddLotPolicy.ROUND_DOWN_EVEN_LOT:
        if even_qty <= 0:
            return GateVerdict(False, "ODD_LOT_ONLY_BLOCKED", {"odd_qty": odd_qty})
        return GateVerdict(
            True,
            "ROUNDED_DOWN_EVEN_LOT",
            {"even_qty": even_qty, "dropped_odd_qty": odd_qty},
        )

    if policy == OddLotPolicy.REJECT_ODD_LOT:
        return GateVerdict(False, "ODD_LOT_REJECTED", {"odd_qty": odd_qty})

    return GateVerdict(
        True,
        "SPLIT_EXPLICIT_PAPER",
        {"even_qty": even_qty, "odd_qty": odd_qty},
    )


def compute_hedge_contracts(
    *,
    portfolio_value: float,
    portfolio_beta: float,
    hedge_ratio: float,
    contract_notional: float,
    available_margin: float,
    required_margin_per_contract: float,
    hedge_book_depth_contracts: float,
    max_liquidity_participation: float = 0.15,
) -> GateVerdict:
    """Tính số HĐ phái sinh có điều chỉnh Beta, Margin IM/VM và giới hạn thanh khoản."""
    values = (
        portfolio_value,
        portfolio_beta,
        hedge_ratio,
        contract_notional,
        available_margin,
        required_margin_per_contract,
        hedge_book_depth_contracts,
    )
    if not all(math.isfinite(v) for v in values) or contract_notional <= 0:
        return GateVerdict(False, "NON_FINITE_HEDGE_INPUT", {})
    if required_margin_per_contract <= 0 or available_margin < 0:
        return GateVerdict(False, "INVALID_MARGIN_SPEC", {"available_margin": available_margin})
    if portfolio_value < 0 or portfolio_beta < 0 or hedge_ratio < 0:
        return GateVerdict(False, "NEGATIVE_EXPOSURE_SPEC", {})

    effective_notional = portfolio_value * portfolio_beta * hedge_ratio
    raw_contracts = max(0.0, effective_notional / contract_notional)
    target_contracts = int(math.floor(raw_contracts))

    max_by_margin = int(math.floor(max(0.0, available_margin) / required_margin_per_contract))
    max_by_liquidity = int(
        math.floor(max(0.0, hedge_book_depth_contracts) * max_liquidity_participation)
    )

    approved_contracts = min(target_contracts, max_by_margin, max_by_liquidity)
    if target_contracts > 0 and approved_contracts == 0:
        return GateVerdict(
            False,
            "HEDGE_CONSTRAINED_TO_ZERO",
            {
                "target_contracts": target_contracts,
                "max_by_margin": max_by_margin,
                "max_by_liquidity": max_by_liquidity,
            },
        )

    return GateVerdict(
        True,
        "OK",
        {
            "target_contracts": target_contracts,
            "approved_contracts": approved_contracts,
            "max_by_margin": max_by_margin,
            "max_by_liquidity": max_by_liquidity,
        },
    )


def build_isolated_checkpoint(
    *,
    chain_head_hash: str,
    record_count: int,
    prev_checkpoint_hash: Optional[str],
    hmac_secret_key: str,
) -> Dict[str, Any]:
    """Neo checkpoint hash tách biệt (cục bộ/miễn phí) để chống truncation/rewrite."""
    payload = {
        "chain_head_hash": chain_head_hash,
        "record_count": record_count,
        "prev_checkpoint_hash": prev_checkpoint_hash or "GENESIS",
        "ts_epoch": int(time.time()),
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(hmac_secret_key.encode("utf-8") + b":" + raw).hexdigest()
    return {**payload, "checkpoint_hmac_sha256": digest}


class DeadManSwitch:
    """Mất heartbeat -> khóa fail-closed và phát tín hiệu CANCEL_ALL_PENDING_ORDERS."""

    def __init__(self, timeout_sec: float = 5.0) -> None:
        self.timeout_sec = max(0.1, float(timeout_sec))
        self._last_heartbeat: Optional[float] = None
        self.tripped = False

    def heartbeat(self, now: Optional[float] = None) -> None:
        self._last_heartbeat = time.monotonic() if now is None else float(now)
        self.tripped = False

    def check(self, now: Optional[float] = None) -> GateVerdict:
        ts = time.monotonic() if now is None else float(now)
        if self._last_heartbeat is None or (ts - self._last_heartbeat) > self.timeout_sec:
            self.tripped = True
            return GateVerdict(
                False,
                "DEAD_MAN_SWITCH_CANCEL_ALL",
                {"action": "CANCEL_ALL_PENDING_ORDERS", "fail_closed": True},
            )
        return GateVerdict(True, "HEARTBEAT_OK", {"tripped": False})


def verify_checkpoint_chain(
    entries: list[Dict[str, Any]],
    *,
    hmac_secret_key: str,
) -> GateVerdict:
    """Xác minh chuỗi checkpoint HMAC-SHA256: chống sửa giữa chừng, cắt đuôi hoặc sai thứ tự."""
    if not hmac_secret_key:
        return GateVerdict(False, "CHECKPOINT_KEY_UNCONFIGURED", {})
    if not entries:
        return GateVerdict(False, "EMPTY_CHECKPOINT_CHAIN", {})

    expected_prev = "GENESIS"
    prev_count = -1
    for idx, entry in enumerate(entries):
        required = ("chain_head_hash", "record_count", "prev_checkpoint_hash", "ts_epoch", "checkpoint_hmac_sha256")
        if not all(k in entry for k in required):
            return GateVerdict(False, "MALFORMED_CHECKPOINT_ENTRY", {"index": idx})
        if entry["prev_checkpoint_hash"] != expected_prev:
            return GateVerdict(False, "CHECKPOINT_CHAIN_BROKEN", {"index": idx})
        rec_count = int(entry["record_count"])
        if rec_count < prev_count:
            return GateVerdict(False, "CHECKPOINT_TRUNCATION_DETECTED", {"index": idx})

        payload = {
            "chain_head_hash": entry["chain_head_hash"],
            "record_count": rec_count,
            "prev_checkpoint_hash": entry["prev_checkpoint_hash"],
            "ts_epoch": int(entry["ts_epoch"]),
        }
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        expected_digest = hashlib.sha256(hmac_secret_key.encode("utf-8") + b":" + raw).hexdigest()
        if entry["checkpoint_hmac_sha256"] != expected_digest:
            return GateVerdict(False, "CHECKPOINT_HMAC_MISMATCH", {"index": idx})

        expected_prev = entry["checkpoint_hmac_sha256"]
        prev_count = rec_count

    return GateVerdict(True, "CHECKPOINT_CHAIN_VALID", {"count": len(entries)})
