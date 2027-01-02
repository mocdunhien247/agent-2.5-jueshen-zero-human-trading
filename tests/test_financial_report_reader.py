import json

from src.audit.financial_report_reader import (
    compare_and_audit_reports,
    export_audit_csv,
    export_audit_json,
    parse_financial_bytes,
    parse_financial_text_dual,
    sample_financial_reports,
)


def test_parse_csv_json_and_dual_text_reports():
    csv_raw = "Tổng Tài sản,1000\nNợ phải trả,400\nVốn chủ sở hữu,600\n".encode()
    assert parse_financial_bytes(csv_raw, "q3.csv")["Tổng Tài sản"] == 1000.0

    json_raw = '{"Tổng Tài sản": 1100, "Nợ phải trả": 450, "Vốn chủ sở hữu": 650}'.encode()
    assert parse_financial_bytes(json_raw, "q4.json")["Vốn chủ sở hữu"] == 650.0

    pasted = "Doanh thu thuần    500.0    540.0\nLợi nhuận sau thuế: 60.0 ; (15.5)\n"
    b_map, c_map = parse_financial_text_dual(pasted)
    assert b_map["Doanh thu thuần"] == 500.0
    assert c_map["Doanh thu thuần"] == 540.0
    assert c_map["Lợi nhuận sau thuế"] == -15.5


def test_audit_detects_balance_arithmetic_and_red_flags_v2():
    q3, q4 = sample_financial_reports()
    q4_broken = dict(q4, **{"Tổng Tài sản": 1300.0, "Lợi nhuận gộp": 200.0})

    res = compare_and_audit_reports(q3, q4_broken, base_label="Q3", curr_label="Q4")
    assert res["paper_only"] is True
    assert res["fail_closed"] is True
    assert res["live_execution"] is False
    assert res["affects_execution"] is False
    assert len(res["audit_sha256"]) == 64

    codes = {f.code for f in res["findings"]}
    assert {"BALANCE_SHEET_MISMATCH", "GROSS_PROFIT_ARITHMETIC_ERROR", "EARNINGS_CASHFLOW_DIVERGENCE", "RECEIVABLES_SURGE", "INVENTORY_BUILDUP", "HIGH_LEVERAGE_DE"} <= codes
    assert "BALANCE_SHEET_MISMATCH" in export_audit_csv(res)
    assert json.loads(export_audit_json(res))["audit_sha256"] == res["audit_sha256"]
