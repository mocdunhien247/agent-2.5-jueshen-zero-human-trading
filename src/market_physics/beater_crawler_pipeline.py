from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Any
from src.market_physics.krx_stream_parser import parse_krx_websocket_frame
from src.market_physics.krx_message_broker import InMemoryMarketMessageBroker

@dataclass(frozen=True)
class ModelFeatureVector:
    symbol: str
    last_price: float
    mid_band_price: float
    band_position_pct: float
    price_change_from_ref_pct: float
    volume: int
    is_ready_for_strategy: bool
    reason: str

class BeaterCrawlerScheduler:
    """Triển khai mô hình Hình 1 & Hình 2 (Tạp chí Tài chính 9/2023):
    Beater/Schedule Bot -> Message Broker -> Parallel Crawler Bots -> Raw-to-Model Feature Pipeline.
    """

    def __init__(self, broker: InMemoryMarketMessageBroker | None = None) -> None:
        self.broker = broker or InMemoryMarketMessageBroker(max_queue_per_topic=256)
        self._scheduled_jobs: list[dict[str, Any]] = []

    def schedule_beater_task(self, job_id: str, source_url: str, interval_sec: int, now_ms: float) -> None:
        """Beater/Schedule Bot đẩy nhiệm vụ thu thập định kỳ vào hàng đợi Message Broker."""
        task = {"job_id": job_id, "source_url": source_url, "interval_sec": max(1, int(interval_sec))}
        self._scheduled_jobs.append(task)
        self.broker.publish(
            topic=f"BEATER.TASK.{job_id}",
            payload=task,
            channel_type="SLOW_CRAWLER",
            now_ms=now_ms,
        )

    def dispatch_crawler_worker(
        self,
        worker_id: str,
        symbol: str,
        fetch_fn: Callable[[str], dict[str, Any]],
        now_ms: float,
    ) -> dict[str, Any]:
        """Bot 1..Bot n thực thi thu thập dữ liệu vĩ mô/cơ bản và đẩy kết quả qua Message Broker."""
        raw_data = fetch_fn(symbol)
        enriched = {"worker_id": worker_id, "symbol": symbol.upper(), "data": raw_data}
        self.broker.publish(
            topic=f"CRAWLER.DATA.{symbol.upper()}",
            payload=enriched,
            channel_type="SLOW_CRAWLER",
            now_ms=now_ms,
        )
        return enriched

    def transform_raw_tick_to_model_features(
        self,
        raw_ws_frame: str | dict,
        feed_age_ms: float = 40.0,
        now_ms: float = 1000.0,
    ) -> ModelFeatureVector:
        """Hệ thống xử lý dữ liệu thô -> Dữ liệu theo mô hình (Hình 1) trước khi cấp cho Chiến lược."""
        tick = parse_krx_websocket_frame(raw_ws_frame, feed_age_ms=feed_age_ms)
        if not tick.is_valid:
            return ModelFeatureVector(
                tick.symbol, 0.0, 0.0, 0.0, 0.0, 0, False, tick.reason
            )

        band_span = max(1e-9, tick.ceiling - tick.floor)
        band_pos = ((tick.last_price - tick.floor) / band_span) * 100.0
        chg_pct = ((tick.last_price - tick.ref_price) / tick.ref_price) * 100.0
        mid_band = (tick.ceiling + tick.floor) * 0.5

        features = ModelFeatureVector(
            symbol=tick.symbol,
            last_price=tick.last_price,
            mid_band_price=round(mid_band, 2),
            band_position_pct=round(band_pos, 2),
            price_change_from_ref_pct=round(chg_pct, 2),
            volume=tick.volume,
            is_ready_for_strategy=True,
            reason="MODEL_FEATURES_READY",
        )
        self.broker.publish(
            topic=f"MODEL.FEATURE.{tick.symbol}",
            payload=features,
            channel_type="FAST_WEBSOCKET",
            now_ms=now_ms,
        )
        return features
