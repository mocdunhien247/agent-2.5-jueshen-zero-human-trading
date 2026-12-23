from __future__ import annotations

import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ALERT_LOG_PATH = Path("data/real_world_alerts.json")

def send_investor_alert(
    symbol: str,
    regime: str,
    verdict: str,
    action_advice: str,
    spot_price: float,
    hedge_contracts: int = 0,
) -> dict[str, Any]:
    """
    Gửi cảnh báo rủi ro thực tế về điện thoại nhà đầu tư qua Telegram Bot API.
    Nếu chưa cấu hình Token, hệ thống tự động lưu vào nhật ký cảnh báo thời gian thực.
    """
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    now_str = datetime.now(timezone.utc).astimezone().strftime("%H:%M:%S %d/%m/%Y")

    msg = (
        f"🛡️ *JUESHEN_ZERO · CẢNH BÁO BẢO VỆ TÀI KHOẢN*\n"
        f"• Thời gian: `{now_str}`\n"
        f"• Thị trường: *{symbol}* (Giá: `{spot_price:,.2f}`)\n"
        f"• Trạng thái rủi ro: *{regime}* — {verdict}\n"
        f"• Hành động khuyến nghị: *{action_advice}*\n"
        + (f"• Phòng hộ phái sinh: *Short {hedge_contracts} HĐ VN30F1M*\n" if hedge_contracts > 0 else "")
        + f"_Chế độ kiểm soát: PAPER_ONLY / Human-Confirmed_"
    )

    delivery_status = "SAVED_LOCAL_FEED (Set TELEGRAM_BOT_TOKEN & TELEGRAM_CHAT_ID for phone push)"
    if bot_token and chat_id:
        try:
            url = f"https://telegram.org{bot_token}/sendMessage"
            payload = json.dumps({"chat_id": chat_id, "text": msg, "parse_mode": "Markdown"}).encode("utf-8")
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=4.0) as resp:
                if resp.status == 200:
                    delivery_status = "SENT_TO_TELEGRAM_PHONE"
        except Exception as exc:
            delivery_status = f"TELEGRAM_RETRY_QUEUED ({exc})"

    ALERT_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    history = json.loads(ALERT_LOG_PATH.read_text(encoding="utf-8")) if ALERT_LOG_PATH.exists() else []
    record = {
        "time": now_str,
        "symbol": symbol,
        "regime": regime,
        "verdict": verdict,
        "advice": action_advice,
        "delivery": delivery_status,
    }
    history = (history + [record])[-30:]
    ALERT_LOG_PATH.write_text(json.dumps(history, indent=2, ensure_ascii=False), encoding="utf-8")
    return record
