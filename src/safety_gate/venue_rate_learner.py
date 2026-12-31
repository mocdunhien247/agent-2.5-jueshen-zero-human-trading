from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

Lane = Literal["RISK_REDUCING", "ENTRY"]


@dataclass(frozen=True)
class VenueRule:
    venue: str
    max_orders_per_sec: int
    max_orders_per_min: int
    max_in_flight: int
    max_queue_depth: int
    burst_allowance: int
    retry_on_timeout: bool
    circuit_breaker_threshold: int
    cooldown_sec: int
    reduce_only_bypasses_entry_cap: bool = True


@dataclass
class VenueRuntimeState:
    rule: VenueRule
    effective_rps: float
    consecutive_throttles: int = 0
    circuit_open_until_ts: float = 0.0
    in_flight: int = 0
    queue_depth: int = 0
    seen_idempotency_keys: set[str] | None = None

    def __post_init__(self) -> None:
        if self.seen_idempotency_keys is None:
            self.seen_idempotency_keys = set()


class VenueRateRegistry:
    """Loads per-venue rules and learns strictly conservative limits (tighten-only)."""

    def __init__(self, rules_path: str | Path = "config/exchange_rate_rules.json") -> None:
        data = json.loads(Path(rules_path).read_text(encoding="utf-8"))
        default_cfg = data["default_fail_closed"]
        self.default_rule = self._parse_rule("default_fail_closed", default_cfg)
        self._states: dict[str, VenueRuntimeState] = {}
        for venue, cfg in data.get("venues", {}).items():
            merged = {**default_cfg, **cfg}
            rule = self._parse_rule(venue, merged)
            self._states[venue] = VenueRuntimeState(rule=rule, effective_rps=float(rule.max_orders_per_sec))

    @staticmethod
    def _parse_rule(venue: str, cfg: dict) -> VenueRule:
        return VenueRule(
            venue=venue,
            max_orders_per_sec=max(1, int(cfg["max_orders_per_sec"])),
            max_orders_per_min=max(1, int(cfg["max_orders_per_min"])),
            max_in_flight=max(1, int(cfg["max_in_flight"])),
            max_queue_depth=max(1, int(cfg["max_queue_depth"])),
            burst_allowance=max(0, int(cfg["burst_allowance"])),
            retry_on_timeout=bool(cfg.get("retry_on_timeout", False)),
            circuit_breaker_threshold=max(1, int(cfg.get("circuit_breaker_threshold", 3))),
            cooldown_sec=max(1, int(cfg.get("cooldown_sec", 30))),
            reduce_only_bypasses_entry_cap=bool(cfg.get("reduce_only_bypasses_entry_cap", True)),
        )

    def state_for(self, venue: str) -> VenueRuntimeState:
        key = venue.strip().lower()
        if key not in self._states:
            self._states[key] = VenueRuntimeState(
                rule=self.default_rule,
                effective_rps=float(self.default_rule.max_orders_per_sec),
            )
        return self._states[key]

    def observe_throttle(self, venue: str, *, now_ts: float, retry_after_sec: float | None = None) -> None:
        st = self.state_for(venue)
        st.consecutive_throttles += 1
        st.effective_rps = max(1.0, st.effective_rps * 0.5)
        cooldown = float(st.rule.cooldown_sec)
        if retry_after_sec is not None and retry_after_sec > 0:
            cooldown = max(cooldown, retry_after_sec)
        if st.consecutive_throttles >= st.rule.circuit_breaker_threshold:
            st.circuit_open_until_ts = max(st.circuit_open_until_ts, now_ts + cooldown)

    def observe_success(self, venue: str, *, step_up: float = 0.25) -> None:
        st = self.state_for(venue)
        st.consecutive_throttles = max(0, st.consecutive_throttles - 1)
        cap = float(st.rule.max_orders_per_sec)
        st.effective_rps = min(cap, st.effective_rps + max(0.0, step_up))

    def admit(
        self,
        *,
        venue: str,
        lane: Lane,
        idempotency_key: str,
        now_ts: float,
        deadline_ts: float,
        position_desync: bool = False,
    ) -> tuple[bool, str]:
        st = self.state_for(venue)
        assert st.seen_idempotency_keys is not None

        if idempotency_key in st.seen_idempotency_keys:
            return False, "DROP_DUPLICATE_IDEMPOTENCY_KEY"
        if now_ts > deadline_ts:
            return False, "DROP_STALE_INTENT"
        if position_desync and lane == "ENTRY":
            return False, "FAIL_CLOSED_POSITION_DESYNC"

        circuit_open = now_ts < st.circuit_open_until_ts
        if circuit_open and lane == "ENTRY":
            return False, "CIRCUIT_OPEN_BLOCK_ENTRY"

        if lane == "ENTRY":
            if st.in_flight >= st.rule.max_in_flight:
                return False, "IN_FLIGHT_CAP_EXCEEDED"
            if st.queue_depth >= st.rule.max_queue_depth:
                return False, "BOUNDED_QUEUE_FULL"

        st.seen_idempotency_keys.add(idempotency_key)
        st.in_flight += 1
        st.queue_depth += 1
        return True, "ADMITTED_PAPER_ONLY"
