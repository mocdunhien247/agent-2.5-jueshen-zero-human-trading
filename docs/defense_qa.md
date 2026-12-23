# Bộ 10 Câu Hỏi Phản Biện Chuyên Sâu & Đáp Án Mẫu — JUESHEN_ZERO (v5.2.0)

> **Tuyên ngôn cốt lõi:** *"Thay vì nghi ngờ quyết định của AI sau khi phát lệnh — hãy khóa chết khả năng sai lầm của nó ngay từ trước khi hành động."*

---

### Câu 1: Tại sao lại cần một lớp "Tường lửa Tiền hành động" (Pre-Action Containment) thay vì chỉ huấn luyện cho AI thông minh hơn?
- **Đáp án mẫu:** Bản chất của mọi mô hình AI (Deep Learning hay LLM) là **xác suất (Probabilistic)** dựa trên dữ liệu quá khứ. Khi thị trường xuất hiện cú sốc ngoài phân phối (**Out-of-Distribution / Black Swan**), AI rất dễ sinh ra ảo giác định lượng và đề xuất lệnh bắt đáy tự sát. Trong thị trường tốc độ cao hoặc chu kỳ thanh toán $T+2.5$, sửa sai sau khi phát lệnh là quá muộn. **JUESHEN_ZERO** tách biệt hoàn toàn giữa *Quyền Đề xuất (AI Policy)* và *Quyền Thực thi (Deterministic Safety Gate)*: AI được tự do đề xuất, nhưng mọi ý định đều bị chặn lại trước cửa ngõ khớp lệnh để kiểm tra qua bộ luật toán học tất định trong **6,48 micro-giây**.

---

### Câu 2: Làm sao ngăn chặn trường hợp AI "hiểu ý con người trên lời nói, nhưng lén lút thực thi tham số lệch chuẩn" (Deceptive Alignment)?
- **Đáp án mẫu:** Hệ thống không tin vào lời giải thích bằng ngôn ngữ tự nhiên của AI. Thông qua module `src/safety_gate/intent_verifier.py` (**Cryptographic Intent Binding**), toàn bộ giới hạn của con người (trần vốn, quy tắc theo từng vùng `S0–S3`, khóa `live_execution = false`) được băm thành một **Chữ ký Ràng buộc Bất biến (`INTENT-SHA256`)**. Bộ định tuyến lệnh (`Order Router`) chỉ thực thi nếu gói tin khớp từng bit với chứng chỉ này; mọi hành vi tự nới room hoặc đánh ngược chiều đều bị triệt tiêu ngay lập tức (`INTENT_VIOLATION`).

---

### Câu 3: Khi cổ phiếu cơ sở trên HOSE bị "nhốt sàn" mất thanh khoản bên mua trong chu kỳ T+2.5, hệ thống bảo vệ tài khoản bằng cách nào?
- **Đáp án mẫu:** Khi hàng chưa về tài khoản ($T+2.5$) và dư mua trên sổ lệnh Level-2 cạn kiệt (`OFI` âm sâu, `Micro-Price` sập về giá sàn), hệ thống kích hoạt máy trạng thái từ **`S0` sang `S2/S3`**:
  1. **Khóa cứng chiều mua mới** trên sàn cơ sở để chấm dứt tình trạng trung bình giá xuống.
  2. **Mở vị thế phòng hộ đối ứng (`Dynamic Overlay`)** bằng cách bán khống (Short) hợp đồng tương lai chỉ số **`VN30F1M`** (giao dịch $T+0$ hai chiều) với tỷ lệ phòng hộ tối ưu phương sai $h_t^*$, giúp phần lãi từ hợp đồng phái sinh bù đắp trực tiếp khoản lỗ tạm thời của danh mục cơ sở.

---

### Câu 4: Nếu hợp đồng phái sinh `VN30F1M` bị chiết khấu quá sâu so với chỉ số cơ sở (Basis âm lớn) lúc thị trường hoảng loạn thì sao?
- **Đáp án mẫu:** Nếu bán khống phái sinh mù quáng khi Basis đã chiết khấu sâu, nhà đầu tư sẽ chịu thiệt hại kép khi thị trường hồi phục (rủi ro Basis). Vì vậy, hàm `compute_hedge_ratio()` trong `src/risk/hedge_engine.py` tích hợp **cơ chế hiệu chỉnh động theo Basis (`Basis-Adjusted Hedge Ratio`)**: khi độ lệch Basis âm vượt ngưỡng cảnh báo, thuật toán tự động giảm tỷ trọng phòng hộ $h_t^*$ xuống mức tối ưu để tránh bán đuổi ở vùng đáy chiết khấu.

---

### Câu 5: Khi thị trường biến động mạnh, Sở Giao dịch / VSD thường nâng tỷ lệ ký quỹ ban đầu (IM) đột ngột. Hệ thống có bị kẹt ký quỹ không?
- **Đáp án mẫu:** Module `src/risk/margin_guard.py` giám sát liên tục tỷ lệ ký quỹ ban đầu tại VSD trong dải động **`17,5% – 25,0%`**. Khi hệ thống chuyển sang trạng thái cảnh báo `S2` hoặc `S3`, `Margin Guard` tự động nâng giả định tỷ lệ ký quỹ lên mức thận trọng (`21,5% – 25,0%`) và tính toán lại số hợp đồng nguyên tối đa cho phép, đảm bảo tài khoản luôn duy trì vùng đệm an toàn và không bao giờ bị gọi ký quỹ (Margin Call) cưỡng bức.

---

### Câu 6: Việc kiểm tra nhiều lớp bảo mật và lưu vết kiểm toán có làm chậm tốc độ giao dịch không?
- **Đáp án mẫu:** Không. Theo kết quả đo lường thực nghiệm trên 2.000 chu kỳ (`benchmarks/latency_benchmark.py`):
  - **Độ trễ lõi (`Core Gate + Hedge Engine`):** Trung vị **`p50 = 6,48 µs`** (`p99 = 11,54 µs`) — nhanh hơn khoảng 150 lần so với ngưỡng SLA 1 mili-giây.
  - **Độ trễ toàn trình (`End-to-End + SHA-256 SQLite Commit`):** Trung vị **`p50 = 0,729 ms`**, hoàn toàn đáp ứng chuẩn giao dịch tần suất cao của các quỹ định lượng.

---

### Câu 7: Nếu bộ lọc chặn quá chặt (Over-Containment), làm sao biết hệ thống đang bảo vệ hiệu quả hay chỉ đang "tê liệt" bỏ lỡ cơ hội?
- **Đáp án mẫu:** Chúng tôi giải quyết bài toán này bằng **Kiểm toán Đối chứng Giả định (`Counterfactual Replay` + `SHA-256 SQLite Ledger`)**. Hệ thống lưu lại toàn bộ cả lệnh được duyệt (`APPROVED`) lẫn lệnh bị chặn (`BLOCKED`) kèm trạng thái thị trường thực tế sau đó. Qua đối chiếu trên kịch bản Stress Test, việc chặn đúng các pha nhiễu và sập sàn giúp bảo toàn thêm **`+6,85% NAV`** (so với không phòng hộ), chứng minh bộ lọc loại bỏ rủi ro đuôi trái thay vì làm tê liệt dòng vốn.

---

### Câu 8: Hệ thống có vi phạm quy định của Ủy ban Chứng khoán Nhà nước (Thông tư 134, Thông tư 73) về việc cấm robot tự động đặt lệnh trên HOSE không?
- **Đáp án mẫu:** Hoàn toàn tuân thủ. **JUESHEN_ZERO** là **hạ tầng phần mềm quản trị rủi ro thuần túy**, không phải công ty chứng khoán hay dịch vụ ủy thác copytrade bán lẻ:
  1. Mặc định hệ thống khóa cứng **`PAPER_ONLY (live_execution = false)`**, không tự ý đẩy lệnh lên sở giao dịch.
  2. Không thực hiện hành vi spam lệnh gây nghẽn hạ tầng; ngược lại, đóng vai trò là **"van điều tiết & kiểm toán"** cho các công ty chứng khoán khi hệ thống **KRX** vận hành chính thức.

---

### Câu 9: Nếu nguồn dữ liệu thị trường (API/WebSocket) bị đứt kết nối hoặc trả về dữ liệu lỗi giữa phiên thì hệ thống xử lý thế nào?
- **Đáp án mẫu:** Hệ thống tuân thủ nguyên tắc **Đóng An Toàn (`Fail-Closed`)**. Bất kỳ tín hiệu nào bị trễ thời gian (`l2_stale_sec`), rỗng hoặc sai định dạng (`EMPTY_OR_INVALID_FEED`) đều lập tức bị khóa chiều mở vị thế mới, tự động chuyển sang nguồn dữ liệu dự phòng an toàn và ghi nhận sự kiện vào sổ cái kiểm toán thay vì để AI đoán mò trên dữ liệu hỏng.

---

### Câu 10: Ngoài chứng khoán Việt Nam (`VN30F1M`), kiến trúc này có thể mở rộng sang các thị trường khác để thương mại hóa B2B không?
- **Đáp án mẫu:** Có. Kiến trúc của **JUESHEN_ZERO** được tách biệt hoàn toàn giữa **Lõi Toán học Quản trị Rủi ro** và **Bộ chuyển đổi Thị trường (`Market Spec & Broker Adapters`)**. Hiện tại hệ thống đã tích hợp sẵn bộ kết nối cho **DNSE Lightspeed**, **SSI FastConnect**, **Binance Futures**, và có thể mở rộng trực tiếp sang **Sở Giao dịch Hàng hóa Việt Nam (MXV)** (giao dịch $T+0$ hai chiều với thanh khoản >10.000 tỷ đồng/ngày) thông qua Python SDK hoặc REST Microservice.
