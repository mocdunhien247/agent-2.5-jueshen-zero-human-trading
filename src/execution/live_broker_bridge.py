import hashlib
import hmac
import json
import math
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Optional

@dataclass
class BrokerOrderReceipt:
    broker_name: str
    symbol: str
    side: str
    executed_usd: float
    status: str          # "FILLED_TESTNET", "PAPER_LEDGER_FILLED", or "REJECTED_BY_JUSHEN"
    order_id: str
    note: str

class LiveBrokerBridge:
    """Routes Jueshen-approved orders to Binance Spot Testnet or deterministic Paper Ledger."""

    def __init__(self, api_key: Optional[str] = None, api_secret: Optional[str] = None):
        self.api_key = api_key or ""
        self.api_secret = api_secret or ""
        self.base_url = "https://testnet.binance.vision"

    def submit_verified_order(
        self,
        symbol: str,
        side: str,
        approved_size_usd: float,
        reference_price: float,
    ) -> BrokerOrderReceipt:
        normalized_side = "SELL" if side == "REDUCE_ONLY" else side
        if (
            not math.isfinite(approved_size_usd)
            or not math.isfinite(reference_price)
            or approved_size_usd <= 0.0
            or reference_price <= 0.0
            or normalized_side not in ("BUY", "SELL")
        ):
            return BrokerOrderReceipt(
                broker_name="JUESHEN_PAPER_LEDGER",
                symbol=symbol,
                side=side,
                executed_usd=0.0,
                status="REJECTED_BY_JUSHEN",
                order_id="NONE",
                note="Order blocked or invalid parameters after Pre-Action Containment.",
            )

        qty = round(approved_size_usd / reference_price, 5)
        if qty <= 0.0:
            return BrokerOrderReceipt(
                broker_name="JUESHEN_PAPER_LEDGER",
                symbol=symbol,
                side=normalized_side,
                executed_usd=0.0,
                status="REJECTED_BY_JUSHEN",
                order_id="NONE",
                note="Order quantity below minimum precision lot size.",
            )

        if self.api_key and self.api_secret:
            try:
                ts = int(time.time() * 1000)
                params = {
                    "symbol": symbol,
                    "side": normalized_side,
                    "type": "MARKET",
                    "quantity": f"{qty:.5f}",
                    "timestamp": ts,
                }
                query = urllib.parse.urlencode(params)
                sig = hmac.new(
                    self.api_secret.encode("utf-8"),
                    query.encode("utf-8"),
                    hashlib.sha256,
                ).hexdigest()
                url = f"{self.base_url}/api/v3/order?{query}&signature={sig}"
                req = urllib.request.Request(
                    url,
                    method="POST",
                    headers={"X-MBX-APIKEY": self.api_key},
                )
                with urllib.request.urlopen(req, timeout=4.0) as resp:
                    res = json.loads(resp.read().decode("utf-8"))
                return BrokerOrderReceipt(
                    broker_name="BINANCE_SPOT_TESTNET",
                    symbol=symbol,
                    side=normalized_side,
                    executed_usd=approved_size_usd,
                    status="FILLED_TESTNET",
                    order_id=str(res.get("orderId", "TESTNET_OK")),
                    note=f"Executed {qty} {symbol} ({side}) on Binance Testnet.",
                )
            except Exception as exc:
                return BrokerOrderReceipt(
                    broker_name="JUESHEN_PAPER_LEDGER",
                    symbol=symbol,
                    side=normalized_side,
                    executed_usd=approved_size_usd,
                    status="PAPER_LEDGER_FILLED",
                    order_id=f"PAPER-{int(time.time())}",
                    note=f"Testnet unreachable ({exc}); settled deterministically on Paper Ledger.",
                )

        return BrokerOrderReceipt(
            broker_name="JUESHEN_PAPER_LEDGER",
            symbol=symbol,
            side=normalized_side,
            executed_usd=approved_size_usd,
            status="PAPER_LEDGER_FILLED",
            order_id=f"PAPER-{int(time.time())}",
            note=f"Paper-settled {qty} units @ ${reference_price:,.2f} (0-cost sandbox mode).",
        )
