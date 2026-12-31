from src.execution.venue_rate_learner import (
    ReplayEvent,
    learn_venue_rate_limit,
    replay_admission_batch,
)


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
