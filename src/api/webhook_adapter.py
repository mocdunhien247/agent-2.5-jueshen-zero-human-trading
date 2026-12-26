from __future__ import annotations

from typing import Any


def normalize_external_webhook(payload: dict[str, Any], source: str = "tradingview") -> dict[str, Any]:
    """Chuẩn hóa JSON từ TradingView Alert hoặc MT5 EA sang định dạng verify-order của Jueshen."""
    if not isinstance(payload, dict):
        raise ValueError("Payload phải là JSON object hợp lệ")

    src_tag = (source or "tradingview").strip().lower()
    raw_action = str(
        payload.get("action")
        or payload.get("side")
        or payload.get("order_type")
        or payload.get("strategy_order_action")
        or payload.get("tradeSide")
        or ""
    ).strip().upper()

    raw_sym = str(payload.get("symbol") or payload.get("ticker") or payload.get("symbolName") or "").upper()
    action_map = {
        "BUY": "BUY",
        "LONG": "BUY",
        "OP_BUY": "BUY",
        "SELL": "SHORT_VN30F" if "VN30" in raw_sym else "SELL",
        "SHORT": "SHORT_VN30F" if "VN30" in raw_sym else "SELL",
        "OP_SELL": "SHORT_VN30F" if "VN30" in raw_sym else "SELL",
    }
    norm_action = action_map.get(raw_action)
    if not norm_action:
        raise ValueError(f"Hành động lệnh không hợp lệ từ {src_tag}: {raw_action!r}")

    symbol = str(payload.get("symbol") or payload.get("ticker") or payload.get("symbolName") or "BTCUSDT").strip().upper()
    price = float(payload.get("price") or payload.get("close") or payload.get("ask") or payload.get("executionPrice") or 0.0)
    qty = float(payload.get("qty") or payload.get("volume") or payload.get("contracts") or payload.get("volumeInUnits") or 0.0)
    size_usd = float(payload.get("size_usd") or (price * qty if price > 0 and qty > 0 else 0.0))

    if size_usd <= 0:
        raise ValueError("Quy mô lệnh (size_usd hoặc price * qty) phải lớn hơn 0")

    # Nếu nguồn ngoài không gửi uncertainty_uq, gán mức mặc định thận trọng (0.28)
    uq_raw = payload.get("uncertainty_uq")
    uncertainty_uq = float(uq_raw) if uq_raw is not None else 0.28

    return {
        "source": src_tag,
        "symbol": symbol,
        "action": norm_action,
        "size_usd": size_usd,
        "uncertainty_uq": uncertainty_uq,
        "comment": str(payload.get("comment") or f"{src_tag}_webhook"),
    }
