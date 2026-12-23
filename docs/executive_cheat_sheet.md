# JUESHEN_ZERO (v5.3.0) — Thẻ Ghi Nhớ Thuyết Trình & Bàn Giao Toàn Diện

> **Câu chốt mở đầu:** *"Thay vì nghi ngờ quyết định của AI sau khi phát lệnh — hãy khóa chết khả năng sai lầm của nó ngay từ trước khi hành động."*

## 1. Bốn Con Số Vàng Thay Cho Lời Nói
- **`6.48 µs` (`p50`):** Độ trễ lõi ra quyết định phòng hộ & kiểm duyệt tiền hành động (`p99 = 11.54 µs`).
- **`0.729 ms` (`p50`):** Độ trễ toàn trình bao gồm ghi sổ cái pháp y mật mã `SHA-256` vào SQLite.
- **`+6.85% NAV`:** Mức bảo toàn giá trị tài sản ròng thực chứng trên kịch bản sập sàn thanh toán `T+2.5`.
- **`55 / 55 Tests`:** 100% bài kiểm thử tự động vượt qua, khóa cứng mặc định **`PAPER_ONLY (live_execution = false)`**.

## 2. Phạm Vi Bảo Vệ Đa Thị Trường (Universal Multi-Asset Coverage)
1. **Chứng khoán Cơ sở Việt Nam (`HOSE / VN30`):** Phát hiện cạn thanh khoản sổ lệnh L2 (`Micro-Price`, `OFI`), khóa chiều mua mới trong chu kỳ `T+2.5` để tránh bẫy nhốt sàn.
2. **Chứng khoán Phái sinh (`VN30F1M`):** Mở vị thế phòng hộ đối ứng $T+0$ hiệu chỉnh theo độ lệch `Basis` và kiểm soát ký quỹ động `VSD IM (17.5%–25.0%)`.
3. **Hàng hóa Phái sinh (`MXV` — Dầu thô `CLE`, Bạc `SIE`, Lúa mì `ZWA`):** Kiểm soát tỷ lệ ký quỹ biến động 2 chiều $T+0$ cho thành viên kinh doanh hàng hóa.
4. **Tài sản Số & Vàng Quốc tế (`BTC`, `ETH`, `SOL`, `PAXG`):** Luồng giá thật miễn phí 24/7 không cần Token kèm bộ định tuyến Binance USD-M Futures.

## 3. Lộ Trình Demo 3 Phút Trên Giao Diện Web
- **00:00 – 00:35:** Bấm **`🟢 Normal (S0)`** $\rightarrow$ Giới thiệu triết lý *Pre-Action Containment* và khóa an toàn `PAPER_ONLY`.
- **00:35 – 01:35:** Bấm **`🔴 Stress T+2.5 (S2)`** $\rightarrow$ Chỉ 3 đồng hồ nhảy số (`P(LOCK) = 88.0%`, `h*_t = 81.7%`), tự động mở `Short 6 HĐ VN30F1M` và cấp chứng chỉ `INTENT-SHA256`.
- **01:35 – 02:15:** Bấm **`⚡ Live Feed (24/7)`** & **`🎛️ Display Layers`** $\rightarrow$ Chứng minh kết nối sổ lệnh thật và khả năng tùy biến lớp hiển thị.
- **02:15 – 03:00:** Chỉ bảng **`Counterfactual Risk Impact`** & **`Stress Replay Ledger`** $\rightarrow$ Nhấn mạnh mức bảo toàn NAV và tính tuân thủ Thông tư 134/73, sẵn sàng cho hạ tầng KRX & triển khai Docker B2B.
