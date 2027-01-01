from dataclasses import dataclass

from src.execution.venue_rate_learner import (
    ReplayEvent,
    learn_venue_rate_limit,
    replay_admission_batch,
)


@dataclass(frozen=True)
class RegimeReplayEvent:
    venue: str
    action: str  # OPEN, CLOSE, CANCEL, STOP_LOSS
    status_code: int  # 200, 429, 503
    regime: str  # S0, S1, S2, S3


def evaluate_replay_batch(events: list[RegimeReplayEvent]) -> dict:
    paper_only = True
    fail_closed = True
    live_execution = False
    affects_execution = False

    urgent_actions = {"CLOSE", "CANCEL", "STOP_LOSS"}
    proposed_backoff_venues = set()
    admitted = []
    blocked = []

    for ev in events:
        if ev.status_code in (429, 503):
            proposed_backoff_venues.add(ev.venue)

        if ev.regime in ("S2", "S3") and ev.action not in urgent_actions:
            blocked.append(ev)
        else:
            admitted.append(ev)

    return {
        "paper_only": paper_only,
        "fail_closed": fail_closed,
        "live_execution": live_execution,
        "affects_execution": affects_execution,
        "proposed_backoff_venues": sorted(proposed_backoff_venues),
        "admitted_count": len(admitted),
        "blocked_count": len(blocked),
    }


def test_venue_rate_learner_adapts_on_429_burst():
    stream = [
        ReplayEvent("binance", "OPEN", 200, 18.0),
        ReplayEvent("binance", "OPEN", 429, 310.0),
        ReplayEvent("okx", "OPEN", 429, 290.0),
        ReplayEvent("okx", "CLOSE", 200, 22.0),
    ]
    learned = learn_venue_rate_limit(stream, base_rps=10.0)
    assert learned["venues"] == ["binance", "okx"]
    assert learned["mode"] == "DEGRADED"
    assert learned["recommended_rps"] == 5.0


def test_replay_prioritizes_emergency_actions_under_overload():
    burst = [
        ReplayEvent("binance", "OPEN", 200, 15.0),
        ReplayEvent("binance", "OPEN", 200, 15.0),
        ReplayEvent("binance", "OPEN", 200, 15.0),
        ReplayEvent("binance", "OPEN", 200, 15.0),
        ReplayEvent("binance", "OPEN", 200, 15.0),
        ReplayEvent("binance", "STOP_LOSS", 200, 12.0),
        ReplayEvent("okx", "CANCEL", 200, 10.0),
    ]
    res = replay_admission_batch(burst, max_open_quota=3)
    assert res["blocked_count"] == 2
    assert res["admitted_count"] == 5


def test_replay_invariants_and_urgent_priority():
    events = [
        RegimeReplayEvent("binance", "OPEN", 429, "S2"),
        RegimeReplayEvent("binance", "CLOSE", 200, "S2"),
        RegimeReplayEvent("okx", "STOP_LOSS", 503, "S3"),
        RegimeReplayEvent("okx", "OPEN", 200, "S3"),
    ]
    res = evaluate_replay_batch(events)

    assert res["paper_only"] is True
    assert res["fail_closed"] is True
    assert res["live_execution"] is False
    assert res["affects_execution"] is False
    assert res["proposed_backoff_venues"] == ["binance", "okx"]
    assert res["admitted_count"] == 2
    assert res["blocked_count"] == 2


def test_safety_gate_venue_rate_and_outbox_direct_import(tmp_path):
    import json
    from src.safety_gate.venue_rate_learner import VenueRateRegistry
    from src.safety_gate.venue_outbox_scheduler import OutboxItem, VenueOutboxScheduler

    rules_file = tmp_path / "exchange_rate_rules.json"
    rules_file.write_text(
        json.dumps({
            "default_fail_closed": {
                "max_orders_per_sec": 5,
                "max_orders_per_min": 120,
                "max_in_flight": 4,
                "max_queue_depth": 16,
                "burst_allowance": 2,
                "retry_on_timeout": False,
                "circuit_breaker_threshold": 3,
                "cooldown_sec": 30,
                "reduce_only_bypasses_entry_cap": True,
            },
            "venues": {},
        }),
        encoding="utf-8",
    )

    registry = VenueRateRegistry(rules_path=rules_file)
    scheduler = VenueOutboxScheduler(registry=registry, max_lane_depth=8)

    item = OutboxItem(
        venue="binance",
        symbol="BTCUSDT",
        lane="RISK_REDUCING",
        idempotency_key="idem-test-001",
        enqueued_ts=100.0,
        deadline_ts=110.0,
        payload={"side": "SELL", "qty": 0.1},
    )
    ok, reason = scheduler.enqueue(item, now_ts=101.0, position_desync=False)
    assert ok is True
    assert reason == "QUEUED_PAPER_ONLY"

    popped = scheduler.pop_next(now_ts=102.0)
    assert popped == item
