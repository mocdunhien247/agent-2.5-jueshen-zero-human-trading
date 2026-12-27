from __future__ import annotations
import threading
from dataclasses import dataclass
from src.market_physics.global_exchange_registry import (
    GLOBAL_EXCHANGES,
    GlobalExchangeSpec,
    validate_global_exchange_order,
)
from src.market_physics.hurst_regime import RollingHurstEstimator
from src.risk.hmm_regime_detector import OnlineTwoStateHMM
from src.risk.kalman_microprice import KalmanMicroPriceFilter
from src.safety_gate.order_throttle_guard import ExchangeOrderThrottleGuard
from src.market_physics.global_session_clock import get_global_exchange_session
from src.risk.global_fx_portfolio_guard import evaluate_global_fx_portfolio_exposure
from src.api.frontier_defense_orchestrator import UnifiedFrontierDefenseOrchestrator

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
    zk_proof_id: str | None = None
    capital_saved_usd: float = 0.0
    kalman_filtered_price: float = 0.0
    hmm_stress_prob: float = 0.0
    hurst_exponent: float = 0.5

class VenueInstrumentPartition:
    """Isolated per-(exchange, symbol) quant state so shocks on one venue never pollute another."""

    def __init__(self) -> None:
        self.kalman = KalmanMicroPriceFilter(process_variance=1e-4, measurement_variance=1e-2)
        self.hmm = OnlineTwoStateHMM()
        self.hurst = RollingHurstEstimator(window=24)
        self.last_price: float | None = None

    def observe(self, price: float) -> tuple[float, float, float]:
        smooth_px = self.kalman.update(price)
        ret = ((price - self.last_price) / self.last_price) if (self.last_price and self.last_price > 0.0) else 0.0
        self.last_price = price
        stress_p = self.hmm.update(ret)
        hurst_h = self.hurst.update(price)
        return round(smooth_px, 6), stress_p, hurst_h

class GlobalPreTradeRouter:
    """Bộ định tuyến tiền giao dịch chuẩn định chế toàn cầu với cách ly trạng thái từng sàn & từng mã."""

    def __init__(self, vault_salt: str = "jueshen-global-sovereign-vault-2026") -> None:
        self._throttles: dict[str, ExchangeOrderThrottleGuard] = {
            code: ExchangeOrderThrottleGuard(
                max_orders_per_sec=spec.max_orders_per_sec,
                max_orders_per_min=spec.max_orders_per_sec * 12,
            )
            for code, spec in GLOBAL_EXCHANGES.items()
        }
        self.frontier = UnifiedFrontierDefenseOrchestrator(vault_salt=vault_salt)
        self._partitions: dict[tuple[str, str], VenueInstrumentPartition] = {}
        self._halted_venues: dict[str, str] = {}
        self._lock = threading.Lock()

    def get_exchange_spec(self, exchange_code: str) -> GlobalExchangeSpec | None:
        return GLOBAL_EXCHANGES.get((exchange_code or "").strip().upper())

    def halt_venue(self, exchange_code: str, reason: str = "VENUE_MANUAL_HALT") -> None:
        key = (exchange_code or "").strip().upper()
        with self._lock:
            self._halted_venues[key] = reason

    def resume_venue(self, exchange_code: str) -> None:
        key = (exchange_code or "").strip().upper()
        with self._lock:
            self._halted_venues.pop(key, None)

    def _get_or_create_partition(self, exchange_code: str, symbol: str) -> VenueInstrumentPartition:
        pkey = (exchange_code, symbol)
        with self._lock:
            part = self._partitions.get(pkey)
            if part is None:
                part = VenueInstrumentPartition()
                self._partitions[pkey] = part
            return part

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
        spot_price_jump_pct: float = 0.25,
        perp_or_futures_jump_pct: float = 0.28,
        order_cancel_rate_pct: float = 25.0,
        real_executed_volume_ratio: float = 0.75,
        secret_strategy_params: dict | None = None,
    ) -> GlobalRoutedDecision:
        key = (exchange_code or "").strip().upper()
        sym = (symbol or "UNKNOWN").strip().upper()
        spec = self.get_exchange_spec(key)
        if spec is None:
            return GlobalRoutedDecision(
                False, key or "UNKNOWN", "Unknown Region", "UNKNOWN", "N/A", 0.0, "N/A", f"UNSUPPORTED_EXCHANGE({key})"
            )

        with self._lock:
            venue_halt_reason = self._halted_venues.get(spec.exchange_code)
        if venue_halt_reason:
            return GlobalRoutedDecision(
                False, spec.exchange_code, spec.region, spec.regulator, spec.settlement_cycle,
                0.0, spec.circuit_breaker_rule, f"VENUE_ISOLATED_HALT({venue_halt_reason})"
            )

        part = self._get_or_create_partition(spec.exchange_code, sym)
        smooth_px, stress_p, hurst_h = part.observe(float(price))

        if stress_p >= 0.90:
            return GlobalRoutedDecision(
                False, spec.exchange_code, spec.region, spec.regulator, spec.settlement_cycle,
                0.0, spec.circuit_breaker_rule, f"HMM_STRESS_REGIME_LOCK(p={stress_p:.2f})[{sym}]",
                None, 0.0, smooth_px, stress_p, hurst_h
            )

        if enforce_session_hours:
            sess = get_global_exchange_session(spec.exchange_code)
            if not sess.allow_new_orders:
                return GlobalRoutedDecision(
                    False, spec.exchange_code, spec.region, spec.regulator, spec.settlement_cycle,
                    0.0, spec.circuit_breaker_rule, f"EXCHANGE_SESSION_LOCKED({sess.phase}:{sess.local_time_str})",
                    None, 0.0, smooth_px, stress_p, hurst_h
                )

        notional_est = max(0.0, float(qty) * float(price))
        f_out = self.frontier.process_order_through_frontier_shield(
            exchange_code=spec.exchange_code,
            symbol=sym,
            public_order_id=f"GLB-{spec.exchange_code}-{int(now_sec * 1000)}",
            order_notional_usd=notional_est,
            secret_strategy_params=secret_strategy_params or {"engine": "Jueshen-v104"},
            spot_price_jump_pct=spot_price_jump_pct,
            perp_or_futures_jump_pct=perp_or_futures_jump_pct,
            order_cancel_rate_pct=order_cancel_rate_pct,
            real_executed_volume_ratio=real_executed_volume_ratio,
            uncertainty_uq=uncertainty_uq,
        )
        if not f_out.approved:
            saved = f_out.blackbox_record.capital_saved_usd if f_out.blackbox_record else 0.0
            return GlobalRoutedDecision(
                False, spec.exchange_code, spec.region, spec.regulator, spec.settlement_cycle,
                0.0, spec.circuit_breaker_rule, f_out.reason, None, saved, smooth_px, stress_p, hurst_h
            )

        t_guard = self._throttles[spec.exchange_code]
        t_res = t_guard.check_and_record(now_sec)
        if not t_res.allowed:
            return GlobalRoutedDecision(
                False, spec.exchange_code, spec.region, spec.regulator, spec.settlement_cycle,
                0.0, spec.circuit_breaker_rule, t_res.reason, None, 0.0, smooth_px, stress_p, hurst_h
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
                    0.0, spec.circuit_breaker_rule, fx_res.reason, None, 0.0, smooth_px, stress_p, hurst_h
                )

        verdict = validate_global_exchange_order(
            exchange_code=spec.exchange_code,
            qty=qty,
            price=price,
            ref_price=ref_price,
            leverage=leverage,
            orders_per_sec=t_res.orders_last_1s,
        )
        zk_id = f_out.zk_proof.proof_id if (verdict.approved and f_out.zk_proof) else None
        return GlobalRoutedDecision(
            approved=verdict.approved,
            exchange_code=spec.exchange_code,
            region=spec.region,
            regulator=spec.regulator,
            settlement_cycle=spec.settlement_cycle,
            normalized_qty=verdict.normalized_qty,
            circuit_breaker_rule=spec.circuit_breaker_rule,
            reason=f"{verdict.reason}[{sym}]",
            zk_proof_id=zk_id,
            capital_saved_usd=0.0,
            kalman_filtered_price=smooth_px,
            hmm_stress_prob=stress_p,
            hurst_exponent=hurst_h,
        )
