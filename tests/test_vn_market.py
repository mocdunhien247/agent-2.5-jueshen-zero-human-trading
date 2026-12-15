from datetime import datetime
from src.market_physics.vn_feed import build_vn_market_telemetry
from src.execution.vn_broker_adapter import VN_TZ, round_hose_tick, detect_hose_session, build_vn_broker_orders, DNSEBrokerClient

def run_vn_market_tests():
    # 1. Bước giá chuẩn HOSE (10đ / 50đ / 100đ)
    assert round_hose_tick(8_456.0) == 8_460.0
    assert round_hose_tick(27_430.0) == 27_450.0
    assert round_hose_tick(148_540.0) == 148_500.0

    # 2. Nhận diện giờ phiên giao dịch Việt Nam (UTC+7)
    t_ato = datetime(2026, 12, 15, 9, 5, tzinfo=VN_TZ)
    assert detect_hose_session(t_ato)[0] == "ATO"
    assert detect_hose_session(datetime(2026, 12, 15, 10, 30, tzinfo=VN_TZ))[0] == "LO"
    assert detect_hose_session(datetime(2026, 12, 15, 14, 35, tzinfo=VN_TZ))[0] == "ATC"

    # 3. Mua tối thiểu 1 cổ phiếu lẻ (bắt buộc lệnh LO kể cả trong giờ ATO)
    one_share_orders = build_vn_broker_orders("FPT.VN", "BUY", 6.0, 148_500.0, fx=25_450.0, now_vn=t_ato)
    assert len(one_share_orders) == 1
    assert one_share_orders[0].quantity_shares == 1 and one_share_orders[0].board_type == "ODD_LOT" and one_share_orders[0].order_type == "LO"

    # 4. Tự động tách lệnh Chẵn (ATO) + Lẻ (LO) khi mua 172 cổ phiếu (~$1,004)
    split_orders = build_vn_broker_orders("FPT.VN", "BUY", 1_004.0, 148_500.0, fx=25_450.0, now_vn=t_ato)
    assert len(split_orders) == 2
    assert split_orders[0].quantity_shares == 100 and split_orders[0].order_type == "ATO"
    assert split_orders[1].quantity_shares == 72 and split_orders[1].order_type == "LO"

    # 5. Biên độ trần/sàn ±7% & Cổng API DNSE Dry-Run
    _, _, tel, _ = build_vn_market_telemetry("FPT.VN", 106_500.0, 100_000.0, 106_500.0, 100_000.0, 1_000_000, 0.2)
    assert tel.dist_to_ceiling_pct == 0.005 and tel.dist_to_floor_pct == 0.135
    res = DNSEBrokerClient(dry_run=True).submit_orders(one_share_orders)
    assert res[0]["status"] == "DRY_RUN_READY" and res[0]["payload"]["quantity"] == 1
    print("=== ALL VIETNAM HOSE/VN30 (1+ SHARE ODD-LOT & SPLIT-LOT) & DNSE TESTS PASSED ===")

if __name__ == "__main__":
    run_vn_market_tests()
