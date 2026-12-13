# Power BI: OlistDW.pbip

Dashboard dạng PBIP (thư mục, git thấy thay đổi theo từng file). Semantic model ở `OlistDW.SemanticModel/definition` (TMDL), report ở `OlistDW.Report/report.json` (sinh bằng `tools/build_report.py`).

## Trang nào trả lời câu hỏi nghiệp vụ nào

| Câu hỏi (báo cáo mục 2) | Trang | Visual / measure chính |
|---|---|---|
| BQ01 Có bao nhiêu đơn, bao nhiêu đơn đã giao? | 1. Tổng quan | Thẻ Số đơn, Số đơn đã giao; donut trạng thái; cột theo bang |
| BQ02 Tỷ lệ đơn giao trễ là bao nhiêu? | 1, 2 | Combo Số đơn + Tỷ lệ giao trễ theo tháng; đường tỷ lệ trễ và tháng trước; thẻ tỷ lệ đúng hạn |
| BQ03 Khách chờ bao lâu? | 2. Giao hàng | Thẻ Số ngày chờ TB / trung vị / P90; bảng theo bang |
| BQ04 Bước nào mất nhiều thời gian nhất? | 2 | Đường Ngày duyệt / chuẩn bị / vận chuyển TB theo tháng |
| BQ05 Đơn trễ thì trễ bao nhiêu ngày? | 2 | Cột Số ngày trễ TB, trung vị, số đơn theo mức trễ |
| BQ06 Bao nhiêu đơn có đánh giá, điểm phân bố thế nào? | 3. Đánh giá khách hàng | Thẻ Số đơn có đánh giá, Tỷ lệ có đánh giá; cột chồng phân bố 1-5 sao |
| BQ07 Đơn trễ và đúng hạn được đánh giá khác nhau thế nào? | 3 | Điểm TB và tỷ lệ 1-2 sao theo kết quả giao; thẻ điểm đúng hạn / trễ |
| BQ08 Bang nào có nhiều đơn trễ nhất? | 2 | Bảng bang: Số đơn trễ, Tỷ trọng đơn trễ, Tỷ lệ giao trễ |
| BQ09 Đơn của danh mục / người bán được giao ra sao? | 4. Danh mục & Người bán | Bảng danh mục, bảng người bán (measure `(theo SP/NB)` dùng TREATAS); cùng bang / khác bang |
| BQ10 Bao nhiêu đơn không đủ dữ liệu để tính KPI? | 5. Chất lượng dữ liệu | Thẻ đủ điều kiện, độ phủ, đơn có lỗi; số đơn theo loại lỗi và trạng thái |
| Kiểm tra từng đơn | 6. Chi tiết đơn hàng | Bảng đơn, lọc theo năm, bang, kết quả giao, danh mục |
| AI tóm tắt, trả lời BQ01..BQ10, giải thích | 7. AI tóm tắt & giải thích | Bảng `ai_cau_hoi`, `ai_insight`, `ai_giai_thich` |
| Hỏi đáp bằng ngôn ngữ tự nhiên | 8. AI hỏi đáp | Bảng `ai_qa_log` |

Số đúng để đối chiếu sau `INC_002` (không lọc): 99.441 đơn; 96.478 đã giao; tỷ lệ trễ 6,77%; đúng hạn 93,23%; độ phủ 99,99%; chờ TB / trung vị / P90 = 12,56 / 10,22 / 23,10 ngày; số ngày trễ TB 10,62, trung vị 7; điểm TB 4,09; tỷ lệ có đánh giá 99,23%; đánh giá 1-2 sao 14,69%; SP chiếm 27,85% số đơn trễ; tiền hàng 13.591.643,70 BRL; đơn có lỗi thời gian 1.382.

## Mở và refresh

1. Chạy ETL đến `INC_002`, chạy `sql_server\09_ai_insight.sql` (tạo bảng AI; chạy lại vẫn an toàn).
2. Mở `OlistDW.pbip`. Máy chủ khác `localhost`: **Transform data → Edit parameters** → `SqlServer`.
3. **Refresh**. Lần đầu có thể hỏi quyền truy cập: chọn Windows, dùng thông tin hiện tại.
4. Trang 7 và 8 trống cho đến khi chạy `python -m ai.insight --save` và `python -m ai.ask --log ...` (xem `ai/README.md`).
5. Máy 8 GB RAM: đóng bớt trình duyệt khi refresh. Power BI Desktop chiếm khoảng 1,5 GB; nếu SQL Server thiếu bộ nhớ, truy vấn sẽ đứng ở trạng thái `RESOURCE_SEMAPHORE` (xem README gốc, mục xử lý sự cố).

## Chỉnh tay trong Desktop sau khi refresh (5-10 phút)

`build_report.py` dựng bố cục và trường dữ liệu; các thiết lập dưới đây làm trong Desktop cho chắc:

1. **Drill-through:** mở trang 6, khung Visualizations → **Drill through**, kéo `dim_geography[state_code]`, `dim_date[year_month]`, `dim_delivery_outcome[outcome_label]`, `dim_product[category_name_english]` vào. Bật **Keep all filters**. Sau đó ở trang 2, nhấp phải một bang trong bảng → **Drill through → 6. Chi tiết đơn hàng**.
2. **Drill-down:** các biểu đồ theo tháng có trục Năm → Quý → Tháng; bấm mũi tên ↓ ở góc visual hoặc **Expand all down one level** để đi xuống, mặc định đang ở mức Năm. Muốn mặc định hiện theo tháng thì bấm **Expand all** hai lần rồi lưu.
3. **Định dạng có điều kiện:** bảng bang (trang 2) cột Tỷ lệ giao trễ → Conditional formatting → Background color (thang màu trắng → đỏ); bảng danh mục, người bán (trang 4) tương tự; cột `confidence` (trang 7) theo giá trị cao / trung_binh / thap.
4. **Word wrap** cho bảng trang 7, 8: Format → Values → Text wrap = On; kéo rộng cột `content`, `evidence`, `reasoning`.
5. **Theme:** View → Themes, chọn một theme; giữ màu đỏ cam cho "trễ", xanh cho "đúng hạn" nếu chỉnh màu series.
6. **Lưu:** File → Save (giữ PBIP). Sau đó File → **Save as** → `powerbi\Dashboard_OlistDW.pbix` (đề yêu cầu nộp .pbix). Không commit `definition/expressions.tmdl` nếu đã đổi tên máy chủ.

Sau khi đã chỉnh tay và lưu, **đừng chạy lại `build_report.py`** (script ghi đè `report.json`).

## Sinh lại report

```powershell
.venv\Scripts\python powerbi\tools\build_report.py
```

Đóng Power BI Desktop trước khi chạy, sau đó mở lại và xem từng trang.
