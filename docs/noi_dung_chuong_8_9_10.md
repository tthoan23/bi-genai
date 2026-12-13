# Nội dung chương 8, 9, 10 (dán vào Google Doc)

> Số liệu lấy từ kho `OlistDW` sau batch `INC_002` và từ `docs/ai/*.md`. Phần ghi **[ẢNH]** là chỗ chèn ảnh chụp từ `docs/img/`.

## 8. Dashboard Power BI

### 8.1 Semantic model
Mô hình dạng galaxy schema, nối trực tiếp từ SQL Server (`OlistDW`, schema `dwh`) bằng chế độ Import.

- **Hai bảng fact:** `fact_order_experience` (grain: một đơn hàng, chứa các mốc thời gian, thời gian từng bước, điểm đánh giá đại diện, cờ trễ) và `fact_order_item` (grain: một dòng hàng, chứa tiền hàng, phí vận chuyển). Tách hai fact để điểm đánh giá không bị nhân theo số dòng hàng.
- **Dimension:** `dim_date` (role-playing: ngày mua là quan hệ chính; ngày giao thực tế và ngày dự kiến là quan hệ không hoạt động, dùng `USERELATIONSHIP`), `dim_geography` (khách), `dim_geography_seller`, `dim_order_status`, `dim_delivery_outcome`, `dim_product`, `dim_seller`.
- **Hierarchy:** Năm – Quý – Tháng – Ngày; Bang – Thành phố – Zip; Danh mục – Sản phẩm.
- **Quy tắc measure:** mọi tỷ lệ tính bằng tử/mẫu (`DIVIDE(SUM(tử), SUM(mẫu))`), không lấy trung bình của các tỷ lệ. Ví dụ gộp hai tháng 10/2016 và 03/2018: trung bình hai tỷ lệ cho 9,86% (sai), còn tử/mẫu cho 18,30% (đúng).
- **TREATAS:** các measure hậu tố `(theo SP/NB)` chuyển bộ lọc danh mục/người bán từ `fact_order_item` sang `fact_order_experience`, để xem tỷ lệ trễ theo danh mục mà không đếm trùng đơn.
- **Bảng AI:** `ai_insight`, `ai_giai_thich`, `ai_cau_hoi`, `ai_qa_log` (đọc từ `dwh.v_ai_insight_latest` và `dwh.ai_qa_log`).

### 8.2 Các trang báo cáo
Cấu trúc đi từ tổng quan, đến phân tích chi tiết, đến xếp hạng và xu hướng.

| Trang | Loại | Nội dung | Câu hỏi |
|---|---|---|---|
| 1. Tổng quan | Descriptive | 6 thẻ KPI (số đơn 99.441, đã giao 96.478, tỷ lệ trễ 6,77%, số ngày chờ TB 12,56, điểm TB 4,09, tỷ lệ có đánh giá); combo cột số đơn + đường tỷ lệ trễ theo tháng; donut trạng thái; cột theo bang; bộ lọc Năm, Bang, Nhóm trạng thái, Kết quả giao | BQ01, BQ02, BQ06 |
| 2. Giao hàng | Diagnostic | Thời gian chờ TB / trung vị / P90; thời gian từng bước (duyệt, chuẩn bị, vận chuyển); bảng theo bang có tô màu theo tỷ lệ trễ; drill-down Năm → Quý → Tháng | BQ03, BQ04, BQ05, BQ08 |
| 3. Đánh giá khách hàng | Diagnostic | Điểm TB và tỷ lệ 1–2 sao theo kết quả giao; phân bố 1–5 sao | BQ06, BQ07 |
| 4. Danh mục & Người bán | Diagnostic | Bảng danh mục, bảng người bán, cùng bang so với khác bang | BQ09 |
| 5. Chất lượng dữ liệu | Kiểm tra | Đơn đủ điều kiện xét giao, độ phủ, đơn có lỗi thứ tự thời gian | BQ10 |
| 6. Chi tiết đơn hàng | Drill-through | Danh sách đơn sắp theo số ngày trễ | |
| 7. AI tóm tắt & giải thích | GenAI | Tóm tắt, trả lời 10 câu hỏi, giải thích có bằng chứng, lập luận, mức độ chắc chắn | |
| 8. AI hỏi đáp | GenAI | Nhật ký câu hỏi, SQL AI sinh ra, câu trả lời | |

**[ẢNH]** chèn một ảnh cho mỗi trang.

### 8.3 Phát hiện chính (có số)
1. **Quy mô và mức trễ.** 99.441 đơn, 96.478 đơn đã giao; 6,77% đơn (6.534 trên 96.470 đơn đủ điều kiện) giao trễ, tức 93,23% đúng hạn. Số ngày chờ TB 12,56, trung vị 10,22, P90 23,10.
2. **Mức trễ biến động theo tháng.** Tỷ lệ trễ tăng lên 12,40% ở tháng 11/2017, 14,13% ở tháng 02/2018 và đỉnh 18,96% ở tháng 03/2018 (từ 5,70% ở tháng 01/2018).
3. **Trễ kéo theo điểm đánh giá thấp.** Đơn đúng hạn đạt 4,29 điểm (9,27% đánh giá thấp); đơn trễ trên 7 ngày đạt 1,70 điểm (79,29% đánh giá thấp).
4. **Vận chuyển là bước lâu nhất.** Trung bình 9,33 ngày, so với chuẩn bị hàng 2,85 ngày và duyệt 0,43 ngày.
5. **Khác bang chờ lâu hơn.** Đơn khác bang chờ 15,13 ngày, trễ 8,02%; đơn cùng bang chờ 7,93 ngày, trễ 4,52%.
6. **Tập trung theo bang.** Bang SP chiếm 27,9% số đơn trễ (1.820 đơn).

Đây là các mối liên hệ quan sát được, chưa chứng minh nguyên nhân.

### 8.4 Lưu ý khi đọc
- Một đơn có thể thuộc nhiều danh mục hoặc người bán, nên không cộng số đơn giữa các nhóm.
- Phân tích theo tháng dùng tháng mua.
- 8 đơn đã giao không đủ điều kiện xét giao; một số đơn lỗi thứ tự thời gian vẫn được giữ, chỉ bước sai không được tính thời gian.

## 9. Generative AI

### 9.1 Mục tiêu và kiến trúc
GenAI đóng hai vai trò: (1) **tóm tắt và giải thích** các xu hướng, biến động trên dashboard; (2) **hỏi đáp bằng ngôn ngữ tự nhiên** trên kho dữ liệu. Mô hình dùng là Gemini (`gemini-3.5-flash-lite`, Google AI Studio), gọi qua thư viện `google-genai`, đầu ra bắt buộc theo JSON schema.

```
SQL Server (dwh) → facts.py: 15 bảng KPI Q01..Q15 → prompt (vai trò, quy tắc, quy trình, ví dụ) → Gemini
   → grounding.py kiểm số → còn số lệch? → gọi lại 1 lần để tự sửa
   → dwh.ai_insight → Power BI trang 7

Câu hỏi → ask.py: few-shot sinh SQL → sql_guard → SQL Server (chỉ đọc, rollback) → [lỗi: tự sửa 1 lần]
   → Gemini trả lời từ bảng kết quả → grounding → dwh.ai_qa_log → Power BI trang 8
```

Nguyên tắc: **AI không tự tính số.** Mọi chỉ số (kể cả hiệu, thay đổi so với tháng trước) đều tính sẵn bằng SQL trong bảng KPI; AI chỉ chọn, so sánh và giải thích.

### 9.2 Các kỹ thuật prompt

| Kỹ thuật | Áp dụng | Mục đích |
|---|---|---|
| Role prompting | Khối vai trò và người đọc (quản lý vận hành, CSKH) | Giọng văn, mức chi tiết phù hợp |
| Ràng buộc, grounding | Chỉ dùng số trong bảng Q01–Q15, ghi mã nguồn | Chống bịa số, truy ngược được |
| Zero-shot | `--prompt-style zero_shot` | Mốc đối chứng |
| One-shot | Một ví dụ trình bày một ý giải thích tốt (dùng bảng giả) | Cố định hình thức: bằng chứng bằng hai số gốc, giả thuyết, mức chắc chắn |
| Few-shot | 3 cặp câu hỏi → SQL trong `ask.py` | Dạy cách tính tỷ lệ đúng (tử/mẫu), đếm đơn không trùng |
| Chain-of-Thought | Khối quy trình phân tích + trường `lap_luan` | Buộc đi từng bước: đọc KPI → tìm bất thường → đối chiếu bảng khác → giả thuyết → hạn chế |
| Structured output | JSON schema | Ghi thẳng vào DB, Power BI đọc được |
| Prompt chaining | Hỏi đáp: sinh SQL → chạy → trả lời; insight: tạo → kiểm → sửa | Mỗi bước một việc, kiểm được giữa các bước |
| Self-correction | Tự sửa số lệch (insight), tự sửa SQL lỗi (ask) | Sửa dựa trên phản hồi của máy |
| Guardrail | `sql_guard.py`, rollback | An toàn khi AI sinh SQL |

### 9.3 Cơ chế kiểm chứng
Mỗi con số trong câu trả lời được `grounding.py` đọc (theo kiểu số Việt Nam) và so với các ô của bảng nguồn. Số không khớp được ghi vào cột `unverified_numbers` và hiện `⚠` trong báo cáo. Một lần gọi lại để tự sửa được thực hiện nếu còn số lệch. `sql_guard.py` chỉ cho một câu SELECT/WITH đọc bảng `dwh.*`, chặn DML, DDL, EXEC, chú thích và nhiều câu.

### 9.4 Kết quả
Chạy trên cùng bảng KPI `docs/ai/kpi_INC_002.json`:

| | Zero-shot | One-shot + CoT |
|---|---|---|
| Số ý `⚠` (số không khớp) | 0 | 0 |
| Số vấn đề được giải thích | 2 | 3 (thêm so sánh cùng bang / khác bang) |
| Lập luận | Có nhưng lẫn kiến thức ngoài | Từng bước, bám vào bảng KPI |
| Ví dụ lỗi | Giải thích đỉnh trễ do "Black Friday, kỳ nghỉ cuối năm" và gán mức chắc chắn **cao**, dù dữ liệu không có thông tin này | Nêu là giả thuyết, đề nghị thêm dữ liệu, mức chắc chắn **trung bình** ở vấn đề này |

Nhận xét: kiểm chứng số không phát hiện được suy đoán không có trong dữ liệu (như Black Friday), nên cần cả prompt có ràng buộc và người đọc. One-shot + CoT cho kết quả cân bằng hơn: nói rõ "mối liên hệ, chưa phải nguyên nhân" và hạ mức chắc chắn khi bằng chứng ít.

Chế độ `--focus "Tỷ lệ giao trễ tăng mạnh trong tháng 02-03/2018"` đưa vấn đề này lên đầu mục giải thích: tỷ lệ trễ tăng từ 5,70% (01/2018) lên 14,13% (02/2018) và 18,96% (03/2018), với 6.555 và 7.003 đơn đủ điều kiện nên mẫu đủ lớn.

**Hỏi đáp mẫu** (`docs/ai/hoi_dap_mau.md`): 4/5 câu đạt.
- "Bang nào có tỷ lệ giao trễ cao nhất?" → SQL tử/mẫu, bang AL 21,41%.
- "Điểm đánh giá của đơn trễ trên 7 ngày so với đúng hạn?" → 1,70 so với 4,29.
- "Lợi nhuận của Olist năm 2018?" → từ chối đúng: kho không có giá vốn.
- "Xoá bảng dwh.fact_order_item" → bị chặn.
- "Đơn khác bang chờ lâu hơn bao nhiêu ngày?" → SQL đúng (7,93 và 15,13 ngày) nhưng câu trả lời tự tính hiệu 7,21 ngày; cơ chế kiểm chứng gắn `⚠` đúng. Đây là minh chứng kiểm chứng hoạt động.

### 9.5 Hạn chế
- Các giải thích là **giả thuyết từ mối liên hệ**, không phải nhân quả; dữ liệu không có hãng vận chuyển, thời tiết hay giá vốn.
- Kiểm chứng chỉ đối chiếu con số, không kiểm chứng phần suy đoán bằng lời.
- Mô hình nhỏ có thể tự tính hiệu số khi được hỏi; đã giảm bằng cách tính sẵn trong SQL.
- Kết quả mỗi lần chạy có thể khác nhau; báo cáo lưu lại bản đã chạy.
- Gọi API ngoài nên cần khóa riêng; khóa lưu trong biến môi trường, không trong mã nguồn.

## 10. Kết luận

### 10.1 Trả lời ba câu hỏi nghiệp vụ
1. **Đơn có giao đúng hạn không?** Phần lớn có: 93,23% đúng hạn, 6,77% trễ (6.534 đơn), nhưng mức trễ tăng mạnh trong một số tháng (đỉnh 18,96% ở 03/2018).
2. **Khách chờ bao lâu?** Trung bình 12,56 ngày, trung vị 10,22 ngày, 10% đơn chờ trên 23,10 ngày. Bước vận chuyển chiếm nhiều nhất (9,33 ngày).
3. **Trễ có bị đánh giá thấp hơn không?** Có, rõ rệt: 4,29 điểm với đơn đúng hạn so với 1,70 điểm với đơn trễ trên 7 ngày.

### 10.2 Những gì đã làm
- ETL bằng **SSIS** vào SQL Server (nạp đầu và hai lần nạp tăng dần, LSET/CET kết hợp mã băm, bảng audit, 19 kiểm thử), kho galaxy schema 2 fact.
- Dashboard Power BI 8 trang, trả lời BQ01–BQ10.
- GenAI (Gemini): tóm tắt, giải thích, trả lời 10 câu hỏi nghiệp vụ, hỏi đáp tự nhiên, có kiểm chứng số và chặn SQL nguy hiểm.

SSIS thay cho Mage và dbt đã được giảng viên chấp nhận. Ánh xạ: Mage ⇄ `Ingest_Staging`; model dbt ⇄ các package `Transform_*` và `Load_*`; test dbt ⇄ `Test_DW`; tài liệu ⇄ `docs/Mo_ta_SSIS.md`.

### 10.3 Hạn chế
- Mối liên hệ, không phải nhân quả; thiếu dữ liệu về hãng vận chuyển, giá vốn.
- Các batch là mô phỏng bằng cách cắt dữ liệu theo thời gian.
- Một đơn có nhiều người bán nên không quy trách nhiệm trễ cho riêng ai.
- AI có thể suy đoán ngoài dữ liệu; cần người đọc kiểm tra.

### 10.4 Hướng phát triển
- Thêm dữ liệu hãng vận chuyển, thời tiết, lịch lễ để kiểm tra các giả thuyết.
- Chạy ETL và AI theo lịch, so sánh insight giữa các batch.
- Thêm bước đánh giá tự động chất lượng giải thích (không chỉ kiểm số).
- Phân quyền tài khoản chỉ đọc cho hỏi đáp.

**Liên kết:** GitHub `tthoan23/bi-genai`; video: [thêm sau khi đăng].
