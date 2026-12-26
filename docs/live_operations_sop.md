# AGENT-2.5 // JUESHEN_ZERO — Live Operations SOP & PTRM Compliance Manual

Tài liệu này quy định **Quy trình vận hành chuẩn (Standard Operating Procedure — SOP)** và khung tuân thủ **Quản trị rủi ro tiền giao dịch (Pre-Trade Risk Management — PTRM)** dành cho hệ thống **JUESHEN_ZERO** khi triển khai tại thị trường Việt Nam (HOSE/HNX/VSD) và quốc tế.

---

## 1. Đối Chiếu Tiêu Chuẩn Quản Lý Quốc Tế & Việt Nam (PTRM / Reg SCI / MiFID II)

| Yêu cầu quản lý (SET-TFEX PTRM / Reg SCI / MiFID II / HOSE) | Cơ chế thực thi trong **JUESHEN_ZERO** | Mô-đun kiểm soát |
| :--- | :--- | :--- |
| **1. Sàng lọc lệnh trước khi đẩy ra sàn (PTRM)** | Kiểm duyệt `Pre-Action Safety Gate` dưới `< 1.0 ms` SLA (`p50 ~ 11 µs`) trước khi định tuyến. | `src/safety_gate/`, `src/api/jueshen_sdk.py` |
| **2. Chống thao túng, hủy lệnh ảo (Spoofing) & chẻ lệnh nhiễu** | Bộ lọc vi cấu trúc L2 `Micro-Price` & `OFI` phủ quyết lệnh độc hại (`BLOCKED_PRE_ACTION`), điều tiết tần suất gửi lệnh. | `src/risk/hedge_engine.py`, `smart_order_router.py` |
| **3. Kiểm soát hạn mức ký quỹ (Margin) & tiền mặt** | Áp đặt trần danh nghĩa, ký quỹ ban đầu VSD (`17.5%–25%`), khóa trần tiền mặt `1.0x` và rào chắn pháp lý theo khu vực. | `src/risk/margin_guard.py`, `jurisdiction_guard.py` |
| **4. Chặn chi phí ma sát âm & dồn tương quan** | Phủ quyết lệnh có biên lợi nhuận nhỏ hơn tổng phí (`Commission + Half-Spread + Slippage`) và chặn dồn tỷ trọng nhóm tương quan cao (`> 40% NAV`). | `src/safety_gate/friction_guard.py`, `correlation_guard.py` |
| **5. Lưu giữ nhật ký cấu hình & dấu vết kiểm toán** | Sổ cái **SQLite SHA-256 Hash-Chained** chống sửa đổi, tự động phát hiện sai lệch chuỗi dữ liệu. | `src/audit/forensic_logger.py`, `chain_verifier.py` |
| **6. Quản lý khủng hoảng & ngắt cầu chì khẩn cấp** | Máy trạng thái `S0–S3` tự động ngắt chiều mua khi kẹt thanh khoản `T+2.5`, kích hoạt phòng hộ `VN30F1M` và `SystemCircuitBreaker`. | `src/safety_gate/circuit_breaker.py` |

---

## 2. Quy Trình Vận Hành Thực Chiến 4 Giai Đoạn (4-Phase SOP)

### Giai đoạn 1: Kiểm Tra Tiền Phiên & Khóa Ranh Giới Pháp Lý (Pre-Session Gate)
* **Thời điểm:** Trước 08:45 sáng (giờ Việt Nam) cho phiên HOSE/HNX hoặc trước khi kích hoạt bot 24/7.
* **Hành động bắt buộc:**
  1. Kiểm tra tính toàn vẹn sổ cái kiểm toán: `GET http://localhost:8080/v1/audit/verify`.
  2. Xác nhận hồ sơ khu vực pháp lý (`VN_HOSE_VSD`, `US_SEC_CASH`, hoặc `GLOBAL_CRYPTO_247`) và trần rủi ro tối đa/lệnh (`0.5% – 2.0% NAV`).
  3. Đảm bảo nguồn dữ liệu thị trường tươi mới (`is_stale_feed == False`).

### Giai đoạn 2: Chạy Ngầm Đối Chiếu Lệnh Thật (Shadow Mode — 2 đến 4 Tuần)
* **Nguyên tắc:** Giữ nguyên khóa an toàn `PAPER_ONLY` (`live_execution = false`).
* **Hành động:**
  1. Kết nối tín hiệu từ **TradingView** (`/v1/webhook/tradingview`), **MT5** (`/v1/webhook/mt5`), hoặc **cTrader** (`/v1/webhook/ctrader`).
  2. Theo dõi tỷ lệ lệnh bị phủ quyết bởi `Friction Guard`, `Correlation Guard` và `OOD Regime Drift Guard (UQ > 0.35)`.
  3. Chạy đối chứng cuối ngày để đo lường mức sụt giảm đã tránh được nhờ tường lửa Jueshen.

### Giai đoạn 3: Chuyển Đổi Thực Chiến Từng Phần (Canary Live Rollout)
* **Điều kiện kích hoạt:** Không phát sinh sự cố `Circuit Breaker` trong suốt giai đoạn Shadow Mode.
* **Hành động:**
  1. Chỉ cấp quyền thực thi cho **5% – 10% tổng NAV** thăm dò ban đầu.
  2. Giám sát chặt chẽ quá trình chuyển đổi trạng thái **`S0 → S3`**: tự động chia lô chẵn/lẻ chuẩn HOSE (`S0`), khóa chiều mua (`S1`), bật phòng hộ `Short VN30F1M` (`S2`), và ngắt khẩn cấp (`S3`).

### Giai đoạn 4: Kiểm Toán Hậu Phiên & Tái Hiệu Chuẩn (Post-Session Audit)
* **Hành động sau đóng phiên:**
  1. Xuất và lưu trữ tệp cấu hình `jueshen_policy.json` kèm mã băm `SHA-256`.
  2. Đánh giá định kỳ tham số thuật toán (theo chuẩn đánh giá hàng năm của SET/TFEX): nếu cảnh báo `Regime Drift (UQ > 0.35)` xuất hiện liên tục, tạm dừng giao dịch để hiệu chuẩn lại mô hình thay vì nới lỏng rào chắn rủi ro.
