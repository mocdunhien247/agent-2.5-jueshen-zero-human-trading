from __future__ import annotations
from dataclasses import dataclass
from src.market_physics.global_exchange_registry import (
    GLOBAL_EXCHANGES,
    GlobalExchangeSpec,
    validate_global_exchange_order,
)
from src.safety_gate.order_throttle_guard import ExchangeOrderThrottleGuard
from src.market_physics.global_session_clock import get_global_exchange_session
from src.risk.global_fx_portfolio_guard import evaluate_global_fx_portfolio_exposure

@dataclass(frozen=True)
class GlobalRoutedDecision:
    approved: bool
    exchange_code: str
    region: str
    regulator: str
    settlement_cycle: str
    normalized_qty: float
    circuit_breaker_rule: str
    reason: str

class GlobalPreTradeRouter:
    """Bộ định tuyến kiểm duyệt tiền giao dịch chuẩn định chế cho tất cả các sàn toàn cầu."""

    def __init__(self) -> None:
        self._throttles: dict[str, ExchangeOrderThrottleGuard] = {
            code: ExchangeOrderThrottleGuard(
                max_orders_per_sec=spec.max_orders_per_sec,
                max_orders_per_min=spec.max_orders_per_sec * 12,
            )
            for code, spec in GLOBAL_EXCHANGES.items()
        }

    def get_exchange_spec(self, exchange_code: str) -> GlobalExchangeSpec | None:
        return GLOBAL_EXCHANGES.get((exchange_code or "").strip().upper())

    def evaluate_order(
        self,
        exchange_code: str,
        symbol: str,
        qty: float,
        price: float,
        ref_price: float,
        leverage: float = 1.0,
        uncertainty_uq: float = 0.15,
        now_sec: float = 1.0,
        enforce_session_hours: bool = False,
        total_nav_usd: float | None = None,
        current_global_exposure_usd: float = 0.0,
    ) -> GlobalRoutedDecision:
        key = (exchange_code or "").strip().upper()
        spec = self.get_exchange_spec(key)
        if spec is None:
            return GlobalRoutedDecision(
                False, key or "UNKNOWN", "Unknown Region", "UNKNOWN", "N/A", 0.0, "N/A", f"UNSUPPORTED_EXCHANGE({key})"
            )

        if enforce_session_hours:
            sess = get_global_exchange_session(spec.exchange_code)
            if not sess.allow_new_orders:
                return GlobalRoutedDecision(
                    False, spec.exchange_code, spec.region, spec.regulator, spec.settlement_cycle,
                    0.0, spec.circuit_breaker_rule, f"EXCHANGE_SESSION_LOCKED({sess.phase}:{sess.local_time_str})"
                )

        if uncertainty_uq > 0.35:
            return GlobalRoutedDecision(
                False, spec.exchange_code, spec.region, spec.regulator, spec.settlement_cycle,
                0.0, spec.circuit_breaker_rule, f"OOD_REGIME_DRIFT_BLOCKED(UQ={uncertainty_uq:.2f}>0.35)"
            )

        t_guard = self._throttles[spec.exchange_code]
        t_res = t_guard.check_and_record(now_sec)
        if not t_res.allowed:
            return GlobalRoutedDecision(
                False, spec.exchange_code, spec.region, spec.regulator, spec.settlement_cycle,
                0.0, spec.circuit_breaker_rule, t_res.reason
            )

        if total_nav_usd is not None:
            fx_res = evaluate_global_fx_portfolio_exposure(
                exchange_code=spec.exchange_code,
                native_notional=qty * price,
                current_global_exposure_usd=current_global_exposure_usd,
                total_nav_usd=total_nav_usd,
            )
            if not fx_res.approved:
                return GlobalRoutedDecision(
                    False, spec.exchange_code, spec.region, spec.regulator, spec.settlement_cycle,
                    0.0, spec.circuit_breaker_rule, fx_res.reason
                )

        verdict = validate_global_exchange_order(
            exchange_code=spec.exchange_code,
            qty=qty,
            price=price,
            ref_price=ref_price,
            leverage=leverage,
            orders_per_sec=t_res.orders_last_1s,
        )
        return GlobalRoutedDecision(
            approved=verdict.approved,
            exchange_code=spec.exchange_code,
            region=spec.region,
            regulator=spec.regulator,
            settlement_cycle=spec.settlement_cycle,
            normalized_qty=verdict.normalized_qty,
            circuit_breaker_rule=spec.circuit_breaker_rule,
            reason=f"{verdict.reason}[{symbol.strip().upper()}]",
        )
