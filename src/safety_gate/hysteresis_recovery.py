import math
from src.safety_gate.pre_action_verifier import SafeActionEnvelope

class HysteresisRecoveryController:
    def __init__(self, unlock_ood_threshold: float = 0.45, required_stable_ticks: int = 3, canary_steps: tuple = (0.15, 0.40, 1.00)):
        if not canary_steps:
            raise ValueError("canary_steps must not be empty")
        self.unlock_ood_threshold = unlock_ood_threshold
        self.required_stable_ticks = max(1, required_stable_ticks)
        self.canary_steps = canary_steps
        self.is_locked = False
        self.stable_counter = 0
        self.canary_stage = len(canary_steps) - 1

    def apply_recovery_policy(self, envelope: SafeActionEnvelope, current_ood: float) -> SafeActionEnvelope:
        if current_ood is None or not math.isfinite(current_ood) or current_ood < 0.0:
            self.is_locked = True
            self.stable_counter = 0
            self.canary_stage = 0
            return SafeActionEnvelope(["HOLD", "REDUCE_ONLY"], 0.0, "CORRUPTED_OOD_FAIL_CLOSED", envelope.latency_ms)

        if envelope.max_position_usd <= 0.0 or "BUY" not in envelope.allowed_actions:
            self.is_locked = True
            self.stable_counter = 0
            self.canary_stage = 0
            return envelope

        if self.is_locked:
            if current_ood <= self.unlock_ood_threshold:
                self.stable_counter += 1
                if self.stable_counter >= self.required_stable_ticks:
                    self.is_locked = False
                    self.canary_stage = 0
            else:
                self.stable_counter = 0
            if self.is_locked:
                return SafeActionEnvelope(["HOLD", "REDUCE_ONLY"], 0.0, f"HYSTERESIS_COOLING ({self.stable_counter}/{self.required_stable_ticks})", envelope.latency_ms)

        scale = self.canary_steps[self.canary_stage]
        if self.canary_stage < len(self.canary_steps) - 1:
            self.canary_stage += 1
        return SafeActionEnvelope(envelope.allowed_actions, round(envelope.max_position_usd * scale, 2), f"CANARY_SCALE_{int(scale * 100)}%", envelope.latency_ms)
