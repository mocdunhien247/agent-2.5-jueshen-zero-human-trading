import json
from datetime import datetime, timezone
from pathlib import Path

CFG_PATH = Path("artifacts/promoted_config.json")
LEDGER_PATH = Path("artifacts/paper_ledger.json")

def run_paper_cycle(fee_bps: float = 5.0, slip_bps: float = 3.0) -> dict:
    cfg = json.loads(CFG_PATH.read_text(encoding="utf-8")) if CFG_PATH.exists() else {}
    metrics = cfg.get("metrics", {})
    params = cfg.get("params", {})
    promoted = bool(cfg.get("promoted", False))

    ledger = json.loads(LEDGER_PATH.read_text(encoding="utf-8")) if LEDGER_PATH.exists() else {
        "mode": "paper_simulation_fail_closed",
        "cash_usd": 10000.0,
        "equity_usd": 10000.0,
        "peak_usd": 10000.0,
        "trades": [],
    }

    cost_rate = (fee_bps + slip_bps) / 10000.0
    risk = float(params.get("risk_per_trade", 0.02))
    raw_ret = float(metrics.get("return_pct", 0.0)) / 100.0
    net_delta = (raw_ret * risk * 10.0) - (cost_rate * ledger["equity_usd"])

    allowed = promoted and bool(params.get("fail_closed", True))
    entry = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "source_mode": cfg.get("source_mode", "n/a"),
        "live_execution": False,
        "fail_closed_locked": True,
        "simulated_fill_allowed": allowed,
        "cost_bps": fee_bps + slip_bps,
        "net_pnl_usd": round(net_delta, 4),
    }
    if allowed:
        ledger["equity_usd"] = round(max(0.0, ledger["equity_usd"] + net_delta), 4)
        ledger["peak_usd"] = round(max(ledger["peak_usd"], ledger["equity_usd"]), 4)
    ledger["trades"].append(entry)
    ledger["trades"] = ledger["trades"][-200:]
    ledger["updated_at"] = entry["ts"]

    LEDGER_PATH.write_text(json.dumps(ledger, indent=2, ensure_ascii=False), encoding="utf-8")
    return entry

if __name__ == "__main__":
    print(json.dumps(run_paper_cycle(), ensure_ascii=False))
