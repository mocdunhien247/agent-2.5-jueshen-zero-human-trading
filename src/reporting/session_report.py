from __future__ import annotations

import csv
import io
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List


@dataclass
class SessionCycleRecord:
    cycle_index: int
    symbol: str
    exchange: str
    match_price: float
    bid_ask_imbalance: float
    dist_to_ceiling_pct: float
    dist_to_floor_pct: float
    trap_is_false_breakout: bool
    trap_score: float
    breaker_tripped: bool
    breaker_reason: str
    decision_status: str
    executed_usd: float
    timestamp_utc: str


class SessionReporter:
    """Tổng hợp nhật ký từng chu kỳ (breaker + bẫy phá vỡ giả + bảng giá) và xuất JSON/CSV miễn phí."""

    def __init__(self) -> None:
        self.records: List[SessionCycleRecord] = []

    def add_record(
        self,
        *,
        cycle_index: int,
        symbol: str,
        exchange: str,
        match_price: float,
        bid_ask_imbalance: float,
        dist_to_ceiling_pct: float,
        dist_to_floor_pct: float,
        trap_is_false_breakout: bool,
        trap_score: float,
        breaker_tripped: bool,
        breaker_reason: str,
        decision_status: str,
        executed_usd: float,
    ) -> SessionCycleRecord:
        rec = SessionCycleRecord(
            cycle_index=cycle_index,
            symbol=symbol,
            exchange=exchange,
            match_price=round(float(match_price), 4),
            bid_ask_imbalance=round(float(bid_ask_imbalance), 4),
            dist_to_ceiling_pct=round(float(dist_to_ceiling_pct), 4),
            dist_to_floor_pct=round(float(dist_to_floor_pct), 4),
            trap_is_false_breakout=bool(trap_is_false_breakout),
            trap_score=round(float(trap_score), 4),
            breaker_tripped=bool(breaker_tripped),
            breaker_reason=str(breaker_reason),
            decision_status=str(decision_status),
            executed_usd=round(float(executed_usd), 2),
            timestamp_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
        self.records.append(rec)
        return rec

    def summary(self) -> Dict[str, Any]:
        total = len(self.records)
        false_breakouts = sum(1 for r in self.records if r.trap_is_false_breakout)
        breaker_trips = sum(1 for r in self.records if r.breaker_tripped)
        avg_imb = round(sum(float(r.bid_ask_imbalance) for r in self.records) / total, 4) if total > 0 else 0.0
        total_executed = round(sum(r.executed_usd for r in self.records), 2)
        latest_reason = self.records[-1].breaker_reason if total > 0 else "NOMINAL"
        return {
            "total_cycles": total,
            "cycles": total,
            "false_breakout_count": false_breakouts,
            "breaker_trip_count": breaker_trips,
            "total_executed_usd": total_executed,
            "avg_imbalance": avg_imb,
            "false_breakout_cycles": false_breakouts,
            "breaker_tripped_cycles": breaker_trips,
            "total_executed_usd": total_executed,
            "latest_breaker_reason": latest_reason,
        }

    def to_rows(self) -> List[Dict[str, Any]]:
        return [asdict(r) for r in self.records]

    def to_json(self) -> str:
        payload = {
            "summary": self.summary(),
            "records": self.to_rows(),
        }
        return json.dumps(payload, indent=2, ensure_ascii=False)

    def to_csv(self) -> str:
        buf = io.StringIO()
        fieldnames = [f.name for f in SessionCycleRecord.__dataclass_fields__.values()]
        writer = csv.DictWriter(buf, fieldnames=fieldnames)
        writer.writeheader()
        for row in self.to_rows():
            writer.writerow(row)
        return buf.getvalue()
