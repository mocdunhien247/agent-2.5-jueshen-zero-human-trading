from dataclasses import dataclass
from typing import Iterable, List, Dict, Any

EMERGENCY_ACTIONS = {"CLOSE", "CANCEL", "STOP_LOSS"}


@dataclass(frozen=True)
class ReplayEvent:
    venue: str
    action: str  # OPEN, CLOSE, CANCEL, STOP_LOSS
    status_code: int  # 200, 429, 503
    latency_ms: float


def learn_venue_rate_limit(events: Iterable[ReplayEvent], base_rps: float = 10.0) -> Dict[str, Any]:
    event_list = list(events)
    venues = sorted({e.venue for e in event_list})
    throttled = sum(1 for e in event_list if e.status_code in (429, 503) or e.latency_ms > 250.0)
    total = len(event_list)
    overload_ratio = (throttled / total) if total > 0 else 0.0

    if overload_ratio >= 0.2:
        recommended_rps = round(base_rps * 0.5, 2)
        mode = "DEGRADED"
    elif overload_ratio > 0:
        recommended_rps = round(base_rps * 0.8, 2)
        mode = "CAUTIOUS"
    else:
        recommended_rps = base_rps
        mode = "NORMAL"

    return {
        "venues": venues,
        "recommended_rps": recommended_rps,
        "mode": mode,
        "overload_ratio": round(overload_ratio, 4),
    }


def replay_admission_batch(events: Iterable[ReplayEvent], max_open_quota: int = 3) -> Dict[str, Any]:
    admitted: List[ReplayEvent] = []
    blocked_count = 0
    open_used = 0

    for ev in events:
        if ev.action in EMERGENCY_ACTIONS:
            admitted.append(ev)
        elif open_used < max_open_quota:
            admitted.append(ev)
            open_used += 1
        else:
            blocked_count += 1

    return {
        "admitted_count": len(admitted),
        "blocked_count": blocked_count,
    }
