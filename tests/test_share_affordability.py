from src.market_physics.share_affordability import calculate_share_affordability, get_watchlist_quotes


def test_affordability_500k_calculation():
    quotes = get_watchlist_quotes()
    assert "MBB.VN" in quotes and "FPT.VN" in quotes

    res = calculate_share_affordability(500_000, 25.40, fee_rate=0.0015)
    assert res["paper_only"] is True
    assert res["affects_execution"] is False
    assert res["price_per_share_vnd"] == 25_400.0
    assert res["max_shares"] == 19
    assert res["even_lot_shares"] == 0
    assert res["odd_lot_shares"] == 19
    assert res["total_cost_vnd"] <= 500_000.0
    assert res["remaining_cash_vnd"] >= 0.0

def test_affordability_exact_boundary_rounding():
    # Kiểm tra trường hợp sát trần ngân sách sau khi làm tròn phí lên
    res = calculate_share_affordability(25_438.0, 25.40, fee_rate=0.0015)
    assert res["max_shares"] == 0
    assert res["total_cost_vnd"] == 0.0
    assert res["remaining_cash_vnd"] == 25_438.0

def test_affordability_insufficient_funds():
    res = calculate_share_affordability(100_000, 136.5)
    assert res["max_shares"] == 0
    assert "Chưa đủ tiền mua 1 cổ phiếu" in res["order_type_note"]

def test_evaluate_custom_odd_lot_from_1_share():
    from src.market_physics.share_affordability import evaluate_custom_share_order

    # Đặt thử 1 cổ phiếu FPT giá 136.5k (136,500 VND) với ngân sách 500,000 VND
    r1 = evaluate_custom_share_order(500_000, 136.5, desired_shares=1)
    assert r1["paper_only"] is True
    assert r1["affects_execution"] is False
    assert r1["desired_shares"] == 1
    assert r1["is_affordable"] is True
    assert r1["lot_label"] == "Lô lẻ (1 CP · bảng lô lẻ 1–99 CP)"
    assert r1["balance_diff_vnd"] > 360_000

    # Đặt thử 4 cổ phiếu FPT (> 500,000 VND) -> báo thiếu tiền rõ ràng
    r4 = evaluate_custom_share_order(500_000, 136.5, desired_shares=4)
    assert r4["is_affordable"] is False
    assert r4["balance_diff_vnd"] < 0

def test_real_vn_quote_normalization_and_fallback():
    from src.market_physics.share_affordability import fetch_real_vn_stock_quote, normalize_vn_symbol

    assert normalize_vn_symbol("fpt") == "FPT.VN"
    q = fetch_real_vn_stock_quote("FPT", allow_network=False)
    assert q["paper_only"] is True
    assert q["affects_execution"] is False
    assert q["symbol"] == "FPT.VN"
    assert q["board_price_k"] > 0
    assert q["ceiling_k"] > q["ref_price_k"] > q["floor_k"]

def test_full_vn_stock_board_table():
    from src.market_physics.share_affordability import fetch_full_vn_stock_board

    rows = fetch_full_vn_stock_board(budget_vnd=500_000, allow_network=False)
    assert len(rows) == 24
    assert rows[0]["Mã CK"] == "FPT"
    assert "Mua tối đa (CP)" in rows[0]
