# Chia việc ôn tập và rà soát đồ án BI Olist

Mỗi người đọc phần của mình trong repo, chạy thử nếu có máy Windows, rồi nộp **một file Markdown 1–2 trang A4** tại `docs/on-tap/<ten>.md`.

## Cấu trúc file nộp (giống nhau cho cả 4 người)

1. **Sơ đồ & Luồng xử lý**: một sơ đồ nhỏ (ASCII hoặc ảnh) và 5–8 dòng mô tả dữ liệu đi qua phần mình phụ trách.
2. **Giải thích "Tại sao làm như vậy?"**: mỗi quyết định thiết kế một đoạn ngắn, có **số liệu thật** (số dòng, số đơn, tỷ lệ, thời gian chạy).
3. **Điểm dễ bị giảng viên hỏi xoáy**: 3–5 câu hỏi kèm câu trả lời ngắn.
4. **Góp ý cho phần nội dung**: chỗ nào trong code hoặc tài liệu sai, thiếu, khó hiểu; đề xuất sửa (chỉ sửa cái cần, không làm thêm tính năng).

Tiêu chí: ngắn, đúng, có số. Không chép lại tài liệu, không đề xuất kiến trúc mới.

## Phân công

| Người | Phần | Đọc ở đâu | Cần làm rõ |
|---|---|---|---|
| **1** | Kiến trúc tổng thể, Extract và nạp Staging | `README.md` mục 1–5, `ssis/OlistETL/OlistETL/Master.dtsx`, `Ingest_Staging.dtsx`, `sql_server/01_audit.sql`, `02_staging.sql`, `04_ingest_helpers.sql`, `08_ingest_ssis.sql`, `scripts/make_batches.py` | Full (`FULL_001`) và Incremental (`INC_001..003`); LSET/CET; băm SHA-256 để bỏ file trùng; bảng `audit.*` ghi gì; chạy lại một batch thì sao |
| **2** | Transform: làm sạch và nghiệp vụ | `Transform_Clean.dtsx`, `Transform_Business.dtsx`, `ssis/OlistETL/queries/`, `sql_server/05_transform_tables.sql`, `ssis/tools/BuildOlistEtl.cs` | Quy tắc chuẩn hoá (zip, tên thành phố, toạ độ); geolocation 1.000.163 → 720.460 dòng và vì sao bỏ trùng bằng SQL thay vì Sort; dòng lỗi vào `reject_row`; 303 đơn lệch tiền thanh toán |
| **3** | Nạp Dimension, Fact và kiểm thử | `Load_Dimensions.dtsx`, `Load_Facts.dtsx`, `Test_DW.dtsx`, `sql_server/06_dwh_tables.sql`, `07_etl_procs.sql` | SCD Type 1; khoá thay thế IDENTITY; dòng Unknown khoá 0 và ngày đặc biệt 0/-1/-2; MERGE theo các đơn bị ảnh hưởng; 19 bài kiểm thử; khi nào mới đẩy LSET |
| **4** | Câu hỏi nghiệp vụ, mô hình galaxy, Power BI và AI | `docs/Mo_ta_SSIS.md` mục 3, `powerbi/OlistDW.SemanticModel/`, `powerbi/OlistDW.Report/`, `ai/README.md` | Grain của 2 fact (đơn / dòng hàng); vì sao `dim_date` có quan hệ không hoạt động; `TREATAS` cho danh mục và người bán; KPI chính (99.441 đơn, trễ 6,77%, điểm 4,09, tiền hàng 13.591.643,70 BRL); AI chỉ dùng số đã tính và tự đối chiếu |

## Hạn và cách nộp

- Mỗi người tạo nhánh riêng, nộp file vào `docs/on-tap/`, mở pull request.
- Người 4 gom phần "Góp ý" của cả nhóm thành một danh sách việc cần sửa trước buổi báo cáo.
