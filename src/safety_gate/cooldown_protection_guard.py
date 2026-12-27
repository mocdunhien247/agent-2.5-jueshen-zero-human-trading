from __future__ import annotations
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class CooldownProtectionVerdict:
    allowed: bool
    remaining_cooldown_sec: float
    reason: str

def evaluate_pair_cooldown_protection(
    consecutive_stoplosses: int,
    seconds_since_last_stoploss: float,
    max_stoploss_streak: int = 2,
    cooldown_duration_sec: float = 900.0,
) -> CooldownProtectionVerdict:
    if not math.isfinite(seconds_since_last_stoploss) or seconds_since_last_stoploss < 0.0:
        return CooldownProtectionVerdict(False, cooldown_duration_sec, 'INVALID_COOLDOWN_TIMER_FAIL_CLOSED')
    if consecutive_stoplosses >= max_stoploss_streak and seconds_since_last_stoploss < cooldown_duration_sec:
        rem = round(cooldown_duration_sec - seconds_since_last_stoploss, 2)
        return CooldownProtectionVerdict(
            False, rem,
            f'STOPLOSS_STREAK_COOLDOWN_LOCK(streak={consecutive_stoplosses},rem={rem:.0f}s)'
        )
    return CooldownProtectionVerdict(True, 0.0, 'COOLDOWN_PROTECTION_CLEAR')
