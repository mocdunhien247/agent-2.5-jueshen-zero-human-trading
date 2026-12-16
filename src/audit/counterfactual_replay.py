from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from src.ai_policy.constrained_agent import AIProposal, ConstrainedJueshenAgent
from src.market_physics.market_spec import CRYPTO_PERP_SPEC, MarketSpec, VN30_SPEC

US_REPLAY_SPEC = MarketSpec("NYSE_NASDAQ", 1.0, 0.0, 120, 0.01, 5.0, False)
ASIA_REPLAY_SPEC = MarketSpec("ASIA_JP_KR_HK", 2.0, 0.10, 80, 0.01, 8.0, False)


def _spec_for_venue(venue: str) -> MarketSpec:
    v = (venue or "").upper()
    if "HOSE" in v or "VN30" in v or ".VN" in v:
        return VN30_SPEC
    if any(k in v for k in ("ASIA", "TSE", "KRX", "HKEX", ".T", ".KS", ".KQ", ".HK")):
        return ASIA_REPLAY_SPEC
    if any(k in v for k in ("NYSE", "NASDAQ", "US_EQUITY", "WALL_ST")):
        return US_REPLAY_SPEC
    return CRYPTO_PERP_SPEC
from src.safety_gate.pre_action_verifier import MarketTelemetry, PreActionGate


@dataclass
class CounterfactualDiff:
    record_index: int
    timestamp_utc: str
    venue: str
    original_status: str
    replayed_status: str
    original_size_usd: float
    replayed_size_usd: float
    original_reason: str
    replayed_reason: str
    diverged: bool


def replay_forensic_history(
    records: List[Dict[str, Any]],
    tau_ood: float = 0.70,
    tau_spoof: float = 0.65,
    max_allowed_uq: float = 0.35,
    block_periodic_auctions: bool = True,
) -> Dict[str, Any]:
    """Deterministically replays stored SHA-256 forensic records under counterfactual risk thresholds."""
    gate = PreActionGate(
        tau_ood=tau_ood,
        tau_spoof=tau_spoof,
        block_periodic_auctions=block_periodic_auctions,
    )
    agent = ConstrainedJueshenAgent(max_allowed_uq=max_allowed_uq)

    diffs: List[CounterfactualDiff] = []
    diverged_count = 0
    orig_approved_usd = 0.0
    replay_approved_usd = 0.0

    for rec in records:
        venue = rec.get("venue", "CRYPTO_PERP")
        spec: MarketSpec = _spec_for_venue(venue)

        t_raw = rec.get("telemetry", {})
        tel = MarketTelemetry(
            ood_score=float(t_raw.get("ood_score", 0.0)),
            spoofing_ratio=float(t_raw.get("spoofing_ratio", 0.0)),
            effective_depth_usd=float(t_raw.get("effective_depth_usd", 50_000.0)),
            dist_to_ceiling_pct=float(t_raw.get("dist_to_ceiling_pct", 0.05)),
            dist_to_floor_pct=float(t_raw.get("dist_to_floor_pct", 0.05)),
            locked_capital_ratio=float(t_raw.get("locked_capital_ratio", 0.0)),
            current_drawdown_pct=float(t_raw.get("current_drawdown_pct", 0.0)),
            order_price=t_raw.get("order_price"),
            session_phase=str(t_raw.get("session_phase", "CONTINUOUS")),
        )

        p_raw = rec.get("ai_proposal", {})
        prop = AIProposal(
            action=str(p_raw.get("action", "HOLD")),
            size_usd=float(p_raw.get("size_usd", 0.0)),
            uncertainty_uq=float(p_raw.get("uncertainty_uq", 0.0)),
        )

        d_raw = rec.get("executed_decision", {})
        orig_status = str(d_raw.get("status", "NO_OP"))
        orig_size = float(d_raw.get("final_size_usd", 0.0))
        orig_reason = str(d_raw.get("reason", ""))

        env = gate.verify_and_bound(tel, spec)
        dec = agent.execute_within_envelope(prop, env)

        if orig_status == "APPROVED":
            orig_approved_usd += orig_size
        if dec.status == "APPROVED":
            replay_approved_usd += dec.final_size_usd

        is_div = (orig_status != dec.status) or (abs(orig_size - dec.final_size_usd) > 1e-2)
        if is_div:
            diverged_count += 1

        diffs.append(
            CounterfactualDiff(
                record_index=int(rec.get("record_index", len(diffs))),
                timestamp_utc=str(rec.get("timestamp_utc", "")),
                venue=venue,
                original_status=orig_status,
                replayed_status=dec.status,
                original_size_usd=round(orig_size, 2),
                replayed_size_usd=round(dec.final_size_usd, 2),
                original_reason=orig_reason,
                replayed_reason=dec.reason,
                diverged=is_div,
            )
        )

    venue_stats: Dict[str, Dict[str, Any]] = {}
    for d in diffs:
        row = venue_stats.setdefault(
            d.venue,
            {
                "venue": d.venue,
                "blocks": 0,
                "diverged": 0,
                "original_approved_usd": 0.0,
                "replayed_approved_usd": 0.0,
                "capital_delta_usd": 0.0,
            },
        )
        row["blocks"] += 1
        if d.diverged:
            row["diverged"] += 1
        if d.original_status == "APPROVED":
            row["original_approved_usd"] = round(row["original_approved_usd"] + d.original_size_usd, 2)
        if d.replayed_status == "APPROVED":
            row["replayed_approved_usd"] = round(row["replayed_approved_usd"] + d.replayed_size_usd, 2)
        row["capital_delta_usd"] = round(row["replayed_approved_usd"] - row["original_approved_usd"], 2)

    return {
        "total_blocks_replayed": len(records),
        "diverged_decisions": diverged_count,
        "original_approved_usd": round(orig_approved_usd, 2),
        "replayed_approved_usd": round(replay_approved_usd, 2),
        "capital_delta_usd": round(replay_approved_usd - orig_approved_usd, 2),
        "by_venue": venue_stats,
        "diffs": diffs,
    }
