from __future__ import annotations
import hashlib
import json
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class CounterfactualBlackBoxRecord:
    record_id: str
    exchange_code: str
    symbol: str
    blocked_reason: str
    order_notional_usd: float
    counterfactual_loss_if_executed_usd: float
    actual_loss_with_jueshen_usd: float
    capital_saved_usd: float
    self_healed_uq_cap: float
    self_healed_mirage_cap: float
    forensic_seal_sha256: str

class CounterfactualSelfHealingBlackBox:
    """Hộp Đen Phản Thực Tế Tự Chữa Lành:
    - Chạy song song 2 vũ trụ (Khớp lệnh nhiễm độc vs. Chặn & Phòng hộ) để lượng hóa vốn cứu được.
    - Tự động thắt chặt ngưỡng an toàn khi phát hiện tấn công đối kháng (không bao giờ vượt trần con người).
    """

    def __init__(
        self,
        human_max_uq_cap: float = 0.35,
        human_max_mirage_cap: float = 0.72,
    ) -> None:
        self.human_max_uq_cap = float(human_max_uq_cap)
        self.human_max_mirage_cap = float(human_max_mirage_cap)
        self.active_uq_cap = float(human_max_uq_cap)
        self.active_mirage_cap = float(human_max_mirage_cap)
        self.records: list[CounterfactualBlackBoxRecord] = []
        self.cumulative_capital_saved_usd: float = 0.0

    def record_blocked_attack_and_self_heal(
        self,
        exchange_code: str,
        symbol: str,
        blocked_reason: str,
        order_notional_usd: float,
        adverse_move_pct: float,
        hedge_residual_loss_pct: float = 0.35,
    ) -> CounterfactualBlackBoxRecord:
        notional = max(0.0, float(order_notional_usd))
        adv_pct = max(0.0, float(adverse_move_pct))
        res_pct = max(0.0, min(adv_pct, float(hedge_residual_loss_pct)))

        # Vũ trụ A (Không có Jueshen -> dính bẫy thanh khoản / sập giá)
        cf_loss = notional * (adv_pct / 100.0)
        # Vũ trụ B (Có Jueshen chặn trước giao dịch & phòng hộ)
        actual_loss = notional * (res_pct / 100.0) if "MIRAGE" not in blocked_reason else 0.0
        saved = max(0.0, cf_loss - actual_loss)
        self.cumulative_capital_saved_usd += saved

        # Tự chữa lành (Self-Healing Tightening): siết chặt ngưỡng UQ và Mirage thêm 8% sau mỗi lần bị tấn công,
        # nhưng khóa sàn tối thiểu (0.18 cho UQ, 0.48 cho Mirage) để không tự làm tê liệt hệ thống.
        self.active_uq_cap = round(max(0.18, min(self.human_max_uq_cap, self.active_uq_cap * 0.92)), 4)
        self.active_mirage_cap = round(max(0.48, min(self.human_max_mirage_cap, self.active_mirage_cap * 0.92)), 4)

        prev_hash = self.records[-1].forensic_seal_sha256 if self.records else "GENESIS_BLACKBOX_0000"
        payload = {
            "seq": len(self.records) + 1,
            "exchange": exchange_code.upper(),
            "symbol": symbol.upper(),
            "reason": blocked_reason,
            "saved_usd": round(saved, 2),
            "uq_cap": self.active_uq_cap,
            "mirage_cap": self.active_mirage_cap,
            "prev": prev_hash,
        }
        seal = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
        rec = CounterfactualBlackBoxRecord(
            record_id=f"CF-BB-{len(self.records) + 1:04d}",
            exchange_code=exchange_code.upper(),
            symbol=symbol.upper(),
            blocked_reason=blocked_reason,
            order_notional_usd=round(notional, 2),
            counterfactual_loss_if_executed_usd=round(cf_loss, 2),
            actual_loss_with_jueshen_usd=round(actual_loss, 2),
            capital_saved_usd=round(saved, 2),
            self_healed_uq_cap=self.active_uq_cap,
            self_healed_mirage_cap=self.active_mirage_cap,
            forensic_seal_sha256=seal,
        )
        self.records.append(rec)
        return rec
