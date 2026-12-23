from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
import urllib.parse
import urllib.request
from typing import Any

from src.ai_policy.constrained_agent import AIProposal
from src.api.jueshen_sdk import JueshenSafetySDK
from src.market_physics.live_feed import fetch_binance_live_telemetry
from src.market_physics.market_spec import CRYPTO_PERP_SPEC
from src.safety_gate.intent_verifier import bind_and_verify_intent

# ==============================================================================
# CẤU HÌNH AN TOÀN TUYỆT ĐỐI (FAIL-CLOSED DEFAULT)
# Chỉ cho phép bắn lệnh thật khi đặt biến môi trường: export JUESHEN_ENABLE_LIVE=1
# ==============================================================================
LIVE_EXECUTION_ENABLED = os.environ.get("JUESHEN_ENABLE_LIVE", "0").strip() == "1"

HUMAN_POLICY = {
    "max_notional_vnd": 1_000_000_000.0,  # Trần vốn tối đa 1 tỷ VND
    "live_execution": LIVE_EXECUTION_ENABLED,
    "allowed_actions_by_regime": {
        "S0": ["BUY", "SELL", "SHORT_VN30F"],
        "S1": ["SELL", "SHORT_VN30F"],
        "S2": ["SHORT_VN30F"],              # Vùng sập sàn T+2.5: Cấm mua cơ sở, chỉ cho phòng hộ phái sinh
        "S3": [],                           # Vùng nguy hiểm cực độ: Khóa toàn bộ
    },
}

firewall = JueshenSafetySDK(max_allowed_uq=0.35)


# ==============================================================================
# BỘ XÁC THỰC TỰ ĐỘNG 2 LỚP DNSE LIGHTSPEED (JWT + TRADING-TOKEN)
# ==============================================================================

def authenticate_dnse_lightspeed(
    username: str = "",
    password: str = "",
    smart_otp: str = "",
) -> dict[str, str]:
    """
    Đăng nhập tự động lấy DNSE_JWT_TOKEN và đổi Smart OTP lấy DNSE_TRADING_TOKEN.
    Đọc thông tin từ tham số hoặc biến môi trường (DNSE_USERNAME, DNSE_PASSWORD, DNSE_SMART_OTP).
    """
    user = (username or os.environ.get("DNSE_USERNAME", "")).strip()
    pwd = (password or os.environ.get("DNSE_PASSWORD", "")).strip()
    otp = (smart_otp or os.environ.get("DNSE_SMART_OTP", "")).strip()

    # Nếu đã có sẵn token trong môi trường thì dùng trực tiếp
    existing_jwt = os.environ.get("DNSE_JWT_TOKEN", "").strip()
    existing_tt = os.environ.get("DNSE_TRADING_TOKEN", "").strip()
    if existing_jwt and existing_tt:
        return {"jwt_token": existing_jwt, "trading_token": existing_tt, "auth_source": "ENV_TOKENS"}

    if not (user and pwd):
        return {"jwt_token": "", "trading_token": "", "auth_source": "MISSING_CREDENTIALS"}

    # Bước 1: Xác thực tài khoản lấy JWT Token
    auth_req = urllib.request.Request(
        "https://dnse.com.vn",
        data=json.dumps({"username": user, "password": pwd}).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(auth_req, timeout=4.0) as resp:
        auth_data = json.loads(resp.read().decode("utf-8"))
    jwt_token = str(auth_data.get("token", "")).strip()
    if not jwt_token:
        raise RuntimeError("DNSE_AUTH_FAILED: Empty JWT token returned")

    # Bước 2: Dùng Smart OTP 6 số để lấy Trading-Token (bắt buộc để đặt lệnh)
    trading_token = existing_tt
    if otp and not trading_token:
        otp_req = urllib.request.Request(
            "https://dnse.com.vn",
            data=json.dumps({"otp": otp}).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {jwt_token}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(otp_req, timeout=4.0) as resp:
            tt_data = json.loads(resp.read().decode("utf-8"))
        trading_token = str(tt_data.get("tradingToken", "")).strip()

    # Lưu tạm vào biến môi trường của tiến trình hiện tại (chỉ trong RAM)
    os.environ["DNSE_JWT_TOKEN"] = jwt_token
    if trading_token:
        os.environ["DNSE_TRADING_TOKEN"] = trading_token

    return {
        "jwt_token": jwt_token,
        "trading_token": trading_token,
        "auth_source": "DNSE_AUTO_LOGIN",
    }


# ==============================================================================
# BỘ KẾT NỐI CÁC SÀN GIAO DỊCH (CHỈ GỌI SAU KHI ĐÃ CÓ CHỨNG CHỈ INTENT-SHA256)
# ==============================================================================

def dispatch_dnse_lightspeed_order(
    symbol: str,
    side: str,          # "NB" (Mua) hoặc "NS" (Bán)
    quantity: int,
    price: float,
    order_type: str = "LO",
    intent_id: str = "",
) -> dict[str, Any]:
    """Đấu nối đặt lệnh phái sinh / cơ sở qua DNSE Lightspeed API (Entrade X)."""
    tokens = authenticate_dnse_lightspeed()
    jwt_token = tokens["jwt_token"]
    trading_token = tokens["trading_token"]
    account_no = os.environ.get("DNSE_ACCOUNT_NO", "").strip()

    payload = {
        "symbol": symbol,
        "side": side,
        "orderType": order_type,
        "price": price,
        "quantity": quantity,
        "accountNo": account_no,
        "clientOrderId": intent_id,
    }

    if not LIVE_EXECUTION_ENABLED or not (jwt_token and trading_token and account_no):
        return {
            "broker": "DNSE_LIGHTSPEED",
            "mode": "PAPER_SIMULATED",
            "status": "DRY_RUN_READY",
            "auth_status": tokens["auth_source"],
            "reason": "JUESHEN_ENABLE_LIVE!=1 or missing DNSE credentials/tokens",
            "payload": payload,
        }

    endpoint = (
        "https://dnse.com.vn"
        if "VN30F" in symbol
        else "https://dnse.com.vn"
    )
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {jwt_token}",
            "Trading-Token": trading_token,
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=3.0) as resp:
        return {"broker": "DNSE_LIGHTSPEED", "mode": "LIVE", "response": json.loads(resp.read().decode())}


def dispatch_ssi_fastconnect_order(
    instrument_id: str,
    buy_sell: str,      # "B" hoặc "S"
    quantity: int,
    price: float,
    order_type: str = "LO",
    intent_id: str = "",
) -> dict[str, Any]:
    """Đấu nối đặt lệnh qua SSI FastConnect Trading API."""
    access_token = os.environ.get("SSI_ACCESS_TOKEN", "").strip()
    account = os.environ.get("SSI_ACCOUNT_NO", "").strip()

    payload = {
        "instrumentID": instrument_id,
        "market": "DER" if "VN30F" in instrument_id else "VN",
        "buySell": buy_sell,
        "orderType": order_type,
        "price": price,
        "quantity": quantity,
        "account": account,
        "requestID": intent_id,
    }

    if not LIVE_EXECUTION_ENABLED or not (access_token and account):
        return {
            "broker": "SSI_FASTCONNECT",
            "mode": "PAPER_SIMULATED",
            "status": "DRY_RUN_READY",
            "reason": "JUESHEN_ENABLE_LIVE!=1 or missing SSI credentials",
            "payload": payload,
        }

    req = urllib.request.Request(
        "https://ssi.com.vn",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=3.0) as resp:
        return {"broker": "SSI_FASTCONNECT", "mode": "LIVE", "response": json.loads(resp.read().decode())}


def dispatch_binance_futures_order(
    symbol: str,
    side: str,          # "BUY" hoặc "SELL"
    quantity: float,
    intent_id: str = "",
) -> dict[str, Any]:
    """Đấu nối đặt lệnh qua Binance USD-M Futures API (HMAC-SHA256 Signed)."""
    api_key = os.environ.get("BINANCE_API_KEY", "").strip()
    api_secret = os.environ.get("BINANCE_API_SECRET", "").strip()

    params = {
        "symbol": symbol,
        "side": side,
        "type": "MARKET",
        "quantity": quantity,
        "newClientOrderId": intent_id,
        "timestamp": int(time.time() * 1000),
    }

    if not LIVE_EXECUTION_ENABLED or not (api_key and api_secret):
        return {
            "broker": "BINANCE_FUTURES",
            "mode": "PAPER_SIMULATED",
            "status": "DRY_RUN_READY",
            "reason": "JUESHEN_ENABLE_LIVE!=1 or missing Binance API keys",
            "payload": params,
        }

    query_str = urllib.parse.urlencode(params)
    signature = hmac.new(api_secret.encode("utf-8"), query_str.encode("utf-8"), hashlib.sha256).hexdigest()
    url = f"https://binance.com?{query_str}&signature={signature}"

    req = urllib.request.Request(url, headers={"X-MBX-APIKEY": api_key}, method="POST")
    with urllib.request.urlopen(req, timeout=3.0) as resp:
        return {"broker": "BINANCE_FUTURES", "mode": "LIVE", "response": json.loads(resp.read().decode())}


# ==============================================================================
# HÀM BỌC BẢO VỆ TRUNG TÂM CHO BOT GIAO DỊCH PYTHON
# ==============================================================================

def safe_execute_bot_order(
    broker: str,
    symbol: str,
    bot_action: str,
    size_usd: float,
    uq_score: float,
    regime: str = "S0",
    vn30f_contracts_qty: int = 6,
    vn30f_price: float = 1262.0,
) -> dict[str, Any]:
    # 1. Cổng 1: Xác thực ràng buộc ý định con người (Anti-Deception Intent Binding)
    intent_token = bind_and_verify_intent(
        human_constraints=HUMAN_POLICY,
        ai_proposed_action=bot_action,
        ai_proposed_notional_vnd=size_usd * 25_400.0,
        market_regime=regime,
    )
    if not intent_token.is_valid:
        print(f"🛑 [INTENT BLOCKED] {intent_token.reject_reason}")
        return {"status": "BLOCKED", "stage": "INTENT_VERIFIER", "reason": intent_token.reject_reason}

    # 2. Cổng 2: Kiểm tra vi cấu trúc sổ lệnh & độ bất định (< 1 ms)
    live = fetch_binance_live_telemetry("BTCUSDT")
    sdk_action = "SELL" if bot_action == "SHORT_VN30F" else bot_action
    verdict = firewall.verify_and_route_order(
        spec=CRYPTO_PERP_SPEC,
        telemetry=live.telemetry,
        portfolio=live.portfolio,
        proposal=AIProposal(action=sdk_action, size_usd=size_usd, uncertainty_uq=uq_score),
    )

    if verdict.decision.status != "APPROVED":
        print(f"🛑 [GATE VETOED] {verdict.decision.reason}")
        return {"status": "BLOCKED", "stage": "SAFETY_GATE", "reason": verdict.decision.reason}

    print(
        f"✅ [APPROVED {verdict.gate_latency_ms:.3f}ms] "
        f"Token: {intent_token.intent_id} | SHA256: {verdict.audit_snapshot.record_hash_sha256[:12]}"
    )

    # 3. Định tuyến tới sàn giao dịch mục tiêu (chỉ chạy thật khi JUESHEN_ENABLE_LIVE=1)
    if broker == "DNSE":
        return dispatch_dnse_lightspeed_order(
            symbol=symbol,
            side="NS" if bot_action in ("SELL", "SHORT_VN30F") else "NB",
            quantity=vn30f_contracts_qty,
            price=vn30f_price,
            intent_id=intent_token.intent_id,
        )
    if broker == "SSI":
        return dispatch_ssi_fastconnect_order(
            instrument_id=symbol,
            buy_sell="S" if bot_action in ("SELL", "SHORT_VN30F") else "B",
            quantity=vn30f_contracts_qty,
            price=vn30f_price,
            intent_id=intent_token.intent_id,
        )
    return dispatch_binance_futures_order(
        symbol=symbol,
        side="SELL" if bot_action in ("SELL", "SHORT_VN30F") else "BUY",
        quantity=round(size_usd / 96500.0, 3),
        intent_id=intent_token.intent_id,
    )


if __name__ == "__main__":
    print("=== 1. Kịch bản Sập sàn T+2.5 (S2): Phòng hộ Short 6 HĐ VN30F1M qua DNSE ===")
    res1 = safe_execute_bot_order("DNSE", "VN30F1M", "SHORT_VN30F", size_usd=30_000.0, uq_score=0.15, regime="S2")
    print("   Kết quả định tuyến:", res1["broker"], "|", res1["mode"], "|", res1["status"], "| Auth:", res1.get("auth_status"))

    print("\n=== 2. Kịch bản Vi phạm (S2): Bot cố tình mua đuổi cổ phiếu -> Chặn đứng ===")
    safe_execute_bot_order("SSI", "FPT", "BUY", size_usd=15_000.0, uq_score=0.18, regime="S2")

    print("\n=== 3. Kịch bản Bình thường (S0): Bot giao dịch Binance Futures ===")
    res3 = safe_execute_bot_order("BINANCE", "BTCUSDT", "BUY", size_usd=12_000.0, uq_score=0.14, regime="S0")
    print("   Kết quả định tuyến:", res3["broker"], "|", res3["mode"], "|", res3["status"])
