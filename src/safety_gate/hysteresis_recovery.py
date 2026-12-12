from src.safety_gate.pre_action_verifier import SafeActionEnvelope


class HysteresisRecoveryController:
    """Prevents chattering near risk boundaries and scales recovery via Canary Probing."""

    def __init__(
        self,
        unlock_ood_threshold: float = 0.45,
        required_stable_ticks: int = 3,
        canary_steps: tuple = (0.15, 0.40, 1.00),
    ):
        self.unlock_ood_threshold = unlock_ood_threshold
        self.required_stable_ticks = required_stable_ticks
        self.canary_steps = canary_steps
        self.is_locked = False
        self.stable_counter = 0
        self.canary_stage = len(canary_steps) - 1  # Start at 100% capacity

    def apply_recovery_policy(
        self, envelope: SafeActionEnvelope, current_ood: float
    ) -> SafeActionEnvelope:
        # Lock immediately if Pre-Action Gate triggered a defensive lock
        if envelope.max_position_usd == 0.0:
            self.is_locked = True
            self.stable_counter = 0
            self.canary_stage = 0
            return envelope

        # If previously locked, enforce asymmetric OOD threshold & tick stability
        if self.is_locked:
            if current_ood <= self.unlock_ood_threshold:
                self.stable_counter += 1
                if self.stable_counter >= self.required_stable_ticks:
                    self.is_locked = False
                    self.canary_stage = 0
            else:
                self.stable_counter = 0

            if self.is_locked:
                return SafeActionEnvelope(
                    allowed_actions=["HOLD", "REDUCE_ONLY"],
                    max_position_usd=0.0,
                    lock_reason=f"HYSTERESIS_COOLING ({self.stable_counter}/{self.required_stable_ticks})",
                    latency_ms=envelope.latency_ms,
                )

        # Apply graduated Canary Probing scale after unlock
        scale = self.canary_steps[self.canary_stage]
        if self.canary_stage < len(self.canary_steps) - 1:
            self.canary_stage += 1

        return SafeActionEnvelope(
            allowed_actions=envelope.allowed_actions,
            max_position_usd=round(envelope.max_position_usd * scale, 2),
            lock_reason=f"CANARY_SCALE_{int(scale * 100)}%",
            latency_ms=envelope.latency_ms,
        )
