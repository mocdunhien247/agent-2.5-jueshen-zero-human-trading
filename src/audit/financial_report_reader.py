from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class AuditFinding:
    severity: str
    code: str
    message: str


def _to_float(val: Any) -> float | None:
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip()
    if not s or s in ("-", "--", "N/A", "null", "None"):
        return None
    neg = s.startswith("(") and s.endswith(")")
    if neg:
        s = s[1:-1].strip()
    s = s.replace(",", "").replace(" ", "")
    try:
        num = float(s)
        return -num if neg else num
    except ValueError:
        return None


def parse_financial_bytes(raw_bytes: bytes, filename: str) -> dict[str, float]:
    ext = (filename.rsplit(".", 1)[-1] if "." in filename else "").lower()
    items: dict[str, float] = {}

    if ext == "json":
        data = json.loads(raw_bytes.decode("utf-8-sig"))
        if isinstance(data, dict):
            for k, v in data.items():
                num = _to_float(v)
                if num is not None:
                    items[str(k).strip()] = num
        return items

    if ext == "csv":
        for row in csv.reader(io.StringIO(raw_bytes.decode("utf-8-sig"))):
            if len(row) >= 2 and (num := _to_float(row[1])) is not None and row[0].strip():
                items[row[0].strip()] = num
        return items

    if ext in ("xlsx", "xlsm"):
        try:
            import openpyxl
        except ImportError as exc:
            raise RuntimeError("Thiếu `openpyxl`. Hãy dùng file .csv/.json hoặc chạy `pip install openpyxl`.") from exc
        wb = openpyxl.load_workbook(io.BytesIO(raw_bytes), data_only=True, read_only=True)
        for row in wb.active.iter_rows(values_only=True):
            if row and len(row) >= 2 and row[0] is not None and (num := _to_float(row[1])) is not None:
                items[str(row[0]).strip()] = num
        return items

    raise ValueError(f"Không hỗ trợ định dạng .{ext} (chỉ nhận .csv, .json, .xlsx)")


def parse_financial_text_dual(raw_text: str) -> tuple[dict[str, float], dict[str, float]]:
    """Bóc tách văn bản copy từ PDF/Web/OCR: hỗ trợ bảng 2 cột số (Kỳ trước | Kỳ hiện tại)."""
    base_items: dict[str, float] = {}
    curr_items: dict[str, float] = {}
    for line in raw_text.splitlines():
        parts = [p.strip() for p in re.split(r"\t+|;|:|\s{2,}", line.strip()) if p.strip()]
        if len(parts) < 2:
            continue
        label = parts[0].strip(" -–—:")
        nums = [n for p in parts[1:] if (n := _to_float(p)) is not None]
        if label and len(nums) >= 2:
            base_items[label], curr_items[label] = nums[0], nums[1]
        elif label and len(nums) == 1:
            curr_items[label] = nums[0]
    return base_items, curr_items


def _find_metric(metrics: dict[str, float], aliases: tuple[str, ...]) -> float | None:
    lowered = {k.lower(): v for k, v in metrics.items()}
    for alias in aliases:
        for k, v in lowered.items():
            if alias in k:
                return v
    return None


def compute_financial_ratios(metrics: dict[str, float]) -> dict[str, float | None]:
    assets = _find_metric(metrics, ("tổng tài sản", "total assets"))
    liab = _find_metric(metrics, ("nợ phải trả", "total liabilities"))
    equity = _find_metric(metrics, ("vốn chủ sở hữu", "total equity"))
    c_assets = _find_metric(metrics, ("tài sản ngắn hạn", "current assets"))
    c_liab = _find_metric(metrics, ("nợ ngắn hạn", "current liabilities"))
    rev = _find_metric(metrics, ("doanh thu thuần", "doanh thu", "revenue"))
    gp = _find_metric(metrics, ("lợi nhuận gộp", "gross profit"))
    ni = _find_metric(metrics, ("lợi nhuận sau thuế", "lợi nhuận ròng", "net income"))
    ocf = _find_metric(metrics, ("lưu chuyển tiền thuần từ hđkd", "dòng tiền kinh doanh", "operating cash flow"))

    return {
        "Biên lợi nhuận gộp (%)": round(gp / rev * 100, 2) if gp is not None and rev else None,
        "Biên lợi nhuận ròng (%)": round(ni / rev * 100, 2) if ni is not None and rev else None,
        "Nợ / Vốn chủ sở hữu (D/E)": round(liab / equity, 2) if liab is not None and equity else None,
        "Tỷ lệ Nợ / Tài sản (%)": round(liab / assets * 100, 2) if liab is not None and assets else None,
        "Thanh toán hiện hành": round(c_assets / c_liab, 2) if c_assets is not None and c_liab else None,
        "Chất lượng dòng tiền (OCF/LNST %)": round(ocf / ni * 100, 2) if ocf is not None and ni else None,
    }


def compare_and_audit_reports(
    base_metrics: dict[str, float],
    curr_metrics: dict[str, float],
    *,
    base_label: str = "Kỳ trước",
    curr_label: str = "Kỳ hiện tại",
    tolerance: float = 0.01,
) -> dict[str, Any]:
    findings: list[AuditFinding] = []

    for label, m in ((base_label, base_metrics), (curr_label, curr_metrics)):
        assets = _find_metric(m, ("tổng tài sản", "total assets"))
        liab = _find_metric(m, ("nợ phải trả", "total liabilities"))
        equity = _find_metric(m, ("vốn chủ sở hữu", "total equity"))
        if assets is not None and liab is not None and equity is not None:
            diff = assets - (liab + equity)
            if abs(diff) > tolerance:
                findings.append(AuditFinding("CRITICAL", "BALANCE_SHEET_MISMATCH", f"[{label}] Lệch cân đối Tài sản vs Nợ+VCSH: {diff:+,.2f}."))

        rev = _find_metric(m, ("doanh thu thuần", "revenue"))
        cogs = _find_metric(m, ("giá vốn hàng bán", "cogs"))
        gp = _find_metric(m, ("lợi nhuận gộp", "gross profit"))
        if rev is not None and cogs is not None and gp is not None and abs(gp - (rev - abs(cogs))) > tolerance:
            findings.append(AuditFinding("CRITICAL", "GROSS_PROFIT_ARITHMETIC_ERROR", f"[{label}] Sai cộng dồn Lợi nhuận gộp."))

    rev_b, rev_c = _find_metric(base_metrics, ("doanh thu thuần", "revenue")), _find_metric(curr_metrics, ("doanh thu thuần", "revenue"))
    ni_c = _find_metric(curr_metrics, ("lợi nhuận sau thuế", "net income"))
    ocf_c = _find_metric(curr_metrics, ("lưu chuyển tiền thuần từ hđkd", "operating cash flow"))
    ar_b, ar_c = _find_metric(base_metrics, ("phải thu khách hàng", "accounts receivable")), _find_metric(curr_metrics, ("phải thu khách hàng", "accounts receivable"))
    inv_b, inv_c = _find_metric(base_metrics, ("hàng tồn kho", "inventory")), _find_metric(curr_metrics, ("hàng tồn kho", "inventory"))

    if ni_c is not None and ocf_c is not None and ni_c > 0 and ocf_c < 0:
        findings.append(AuditFinding("WARNING", "EARNINGS_CASHFLOW_DIVERGENCE", f"[{curr_label}] Lãi ròng ({ni_c:,.2f}) nhưng dòng tiền HĐKD âm ({ocf_c:,.2f})."))

    if rev_b and rev_c and rev_b > 0:
        rev_g = (rev_c - rev_b) / abs(rev_b)
        if ar_b and ar_c and ar_b > 0 and ((ar_c - ar_b) / abs(ar_b)) > rev_g + 0.25:
            findings.append(AuditFinding("WARNING", "RECEIVABLES_SURGE", f"[{curr_label}] Khoản phải thu tăng nhanh hơn doanh thu > 25%."))
        if inv_b and inv_c and inv_b > 0 and ((inv_c - inv_b) / abs(inv_b)) > rev_g + 0.25:
            findings.append(AuditFinding("WARNING", "INVENTORY_BUILDUP", f"[{curr_label}] Hàng tồn kho tăng nhanh hơn doanh thu > 25%."))

    ratios_b, ratios_c = compute_financial_ratios(base_metrics), compute_financial_ratios(curr_metrics)
    de_c = ratios_c.get("Nợ / Vốn chủ sở hữu (D/E)")
    if de_c is not None and de_c > 2.0:
        findings.append(AuditFinding("WARNING", "HIGH_LEVERAGE_DE", f"[{curr_label}] Đòn bẩy D/E cao ({de_c:.2f}x > 2.00x)."))

    all_keys = list(dict.fromkeys([*base_metrics.keys(), *curr_metrics.keys()]))
    comparison_rows: list[dict[str, Any]] = []
    for k in all_keys:
        v0, v1 = base_metrics.get(k), curr_metrics.get(k)
        if v0 is None or v1 is None:
            findings.append(AuditFinding("WARNING", "MISSING_METRIC", f"Thiếu chỉ tiêu '{k}' ở một trong hai kỳ."))
            delta, pct = None, None
        else:
            delta = v1 - v0
            pct = (delta / abs(v0) * 100.0) if abs(v0) > 1e-9 else None
            if pct is not None and abs(pct) >= 50.0:
                findings.append(AuditFinding("WARNING", "LARGE_VARIANCE", f"Biến động mạnh ở '{k}': {pct:+.1f}%."))
        comparison_rows.append({"Chỉ tiêu": k, base_label: v0, curr_label: v1, "Chênh lệch": delta, "Biến động (%)": round(pct, 2) if pct is not None else None})

    ratio_rows = [
        {"Chỉ số tài chính": r, base_label: ratios_b.get(r), curr_label: ratios_c.get(r), "Thay đổi": round(ratios_c[r] - ratios_b[r], 2) if ratios_b.get(r) is not None and ratios_c.get(r) is not None else None}
        for r in ratios_c
    ]

    if not findings:
        findings.append(AuditFinding("OK", "CLEAN_AUDIT", "Không phát hiện sai lệch cân đối hoặc bất thường trọng yếu."))

    canonical = json.dumps({"base": base_metrics, "curr": curr_metrics, "rows": comparison_rows, "ratios": ratio_rows}, sort_keys=True, ensure_ascii=False)
    return {
        "paper_only": True,
        "fail_closed": True,
        "live_execution": False,
        "affects_execution": False,
        "audit_sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        "findings": findings,
        "comparison_rows": comparison_rows,
        "ratio_rows": ratio_rows,
    }


def export_audit_csv(audit_res: dict[str, Any]) -> str:
    buf = io.StringIO()
    rows = audit_res.get("comparison_rows", [])
    if rows:
        writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    buf.write(f"\nSHA256,{audit_res.get('audit_sha256', '')}\n")
    for f in audit_res.get("findings", []):
        buf.write(f'{f.severity},{f.code},"{f.message}"\n')
    return buf.getvalue()


def export_audit_json(audit_res: dict[str, Any]) -> str:
    payload = dict(audit_res)
    payload["findings"] = [asdict(f) for f in audit_res.get("findings", [])]
    return json.dumps(payload, ensure_ascii=False, indent=2)


def sample_financial_reports() -> tuple[dict[str, float], dict[str, float]]:
    q3 = {
        "Tổng Tài sản": 1000.0, "Nợ phải trả": 400.0, "Vốn chủ sở hữu": 600.0,
        "Tài sản ngắn hạn": 520.0, "Nợ ngắn hạn": 260.0, "Doanh thu thuần": 500.0,
        "Giá vốn hàng bán": 320.0, "Lợi nhuận gộp": 180.0, "Lợi nhuận sau thuế": 60.0,
        "Lưu chuyển tiền thuần từ HĐKD": 55.0, "Phải thu khách hàng": 120.0, "Hàng tồn kho": 140.0,
    }
    q4 = {
        "Tổng Tài sản": 1250.0, "Nợ phải trả": 860.0, "Vốn chủ sở hữu": 390.0,
        "Tài sản ngắn hạn": 610.0, "Nợ ngắn hạn": 480.0, "Doanh thu thuần": 540.0,
        "Giá vốn hàng bán": 360.0, "Lợi nhuận gộp": 180.0, "Lợi nhuận sau thuế": 72.0,
        "Lưu chuyển tiền thuần từ HĐKD": -18.0, "Phải thu khách hàng": 210.0, "Hàng tồn kho": 235.0,
    }
    return q3, q4
