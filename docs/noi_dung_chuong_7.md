# Nội dung chương 7 và mục 1.4 (dán vào Google Doc)

> Thay cho chương 7 cũ (Mage + DuckDB + dbt). Số liệu lấy từ `docs/Mo_ta_SSIS.md` và kết quả chạy thật trên SQL Server (`OlistDW`). Chỗ **[ẢNH]** là nơi chèn ảnh chụp (tab Progress, `check.cmd`, SSMS).

## Sửa mục 1.4, dòng "Công cụ"

> **Công cụ:** SSIS (SQL Server Integration Services) và SQL Server (bản Developer), Power BI Desktop, Python (Gemini API cho phần AI).
> Đề bài gợi ý Mage, dbt và SQL Server/Postgres/DuckDB; nhóm dùng SSIS thay cho Mage và dbt, và việc này đã được giảng viên chấp nhận. Việc tương ứng: ingestion (Mage) ⇄ `Ingest_Staging`; các model dbt ⇄ `Transform_Clean`, `Transform_Business`, `Load_Dimensions`, `Load_Facts`; test dbt ⇄ `Test_DW` (19 kiểm thử); tài liệu dbt ⇄ `docs/Mo_ta_SSIS.md`.

---

## 7. Triển khai ETL bằng SSIS

### 7.1 Tổng quan
Project SSIS `OlistETL` đưa 9 tệp CSV Olist vào kho dữ liệu SQL Server `OlistDW` theo quy trình **Extract → Validate → Load Staging → Transform → Load Dimensions → Load Facts → Test**. Kho có bốn schema:

| Schema | Vai trò |
|---|---|
| `staging` | Dữ liệu thô theo từng batch, thêm cột truy vết (tệp nguồn, batch) |
| `intermediate` | Dữ liệu đã làm sạch (`cln_*`, 9 bảng) và đã tính nghiệp vụ (`int_*`, 7 bảng) |
| `dwh` | Kho đa chiều: 2 bảng fact, 7 dimension, galaxy schema |
| `audit` | Nhật ký batch, lần chạy, từng bước, LSET/CET, dòng lỗi, kết quả kiểm thử |

```
data/batches/<BatchId>/*.csv → staging.* → intermediate.cln_* → intermediate.int_* → dwh.dim_* / dwh.fact_* → Power BI, GenAI
                                                  audit.* ghi lại mọi bước
```

Bốn đặc điểm chính:
1. **Full Load rồi Incremental Load.** Lần đầu nạp đầy đủ, các lần sau nạp tăng dần; hệ thống tự chọn chế độ.
2. **Dòng lỗi được tách riêng** vào `audit.reject_row`, không làm dừng cả bảng.
3. **Mỗi lần chạy đều ghi lại** trạng thái, số dòng, lỗi; chạy lại không sinh dòng trùng.
4. **Có kiểm thử tự động** (19 kiểm tra) ngay trong quy trình.

### 7.2 Cấu trúc project
Project gồm **7 package** (một package điều phối và sáu package con), mỗi package ứng với một tầng dữ liệu.

| # | Package | Công đoạn | Việc chính |
|---|---|---|---|
| 0 | `Master` | Điều phối | Mở batch (tự chọn FULL hay INCREMENTAL), gọi 6 package con theo thứ tự, chốt SUCCESS hoặc FAILED, đẩy LSET |
| 1 | `Ingest_Staging` | Extract, Validate, Load Staging | Đọc 9 tệp, kiểm tiêu đề và SHA-256, bỏ qua tệp đã nạp, lọc theo LSET/CET và mã băm dòng, tách dòng lỗi |
| 2 | `Transform_Clean` | Làm sạch | Giữ bản mới nhất của mỗi khóa, chuẩn hóa chuỗi (TRIM, bỏ dấu, mã bưu chính 5 chữ số), đổi kiểu, gắn cờ lỗi đọc, bỏ dòng trùng |
| 3 | `Transform_Business` | Tính nghiệp vụ | Vòng đời đơn, đúng hạn hay trễ, thời gian từng bước, đánh giá đại diện, gộp dòng hàng về cấp đơn, đối chiếu thanh toán, xác định đơn bị ảnh hưởng |
| 4 | `Load_Dimensions` | Nạp dimension | Chèn khóa nghiệp vụ mới (khóa thay thế không đổi), cập nhật thuộc tính (SCD loại 1), dựng lịch ngày |
| 5 | `Load_Facts` | Nạp fact | Tra khóa dimension, tính khóa ngày và measure, MERGE các đơn bị ảnh hưởng vào fact |
| 6 | `Test_DW` | Kiểm thử | 19 kiểm tra (7.6) |

**Vì sao tách nhiều package:** lỗi xảy ra ở đâu biết ngay ở đó và có thể chạy lại từ package đó; bước sau dùng kết quả đã lưu của bước trước (ví dụ `Load_Facts` cần khóa của `dim_*`); nguồn là tệp CSV với dữ liệu trùng và thiếu, có hai bảng fact khác grain và yêu cầu Full/Incremental, ghi nhật ký, chạy lại.

**Thành phần dùng chung:** connection manager `OlistDW` (OLE DB, cấp project); tham số project `SqlServerName`, `DatabaseName`, `RawDir`, `BatchId` (đổi `BatchId` để chọn batch cần nạp); locale English (US) cho package và Data Flow để số `58.90` được đọc là số thập phân trên máy cài tiếng Việt.

**[ẢNH]** Control Flow của `Master`.

### 7.3 Điều phối và nạp dữ liệu thô

**`Master`:** `usp_start_run` mở batch và lần chạy (FULL nếu chưa có batch nào thành công, ngược lại INCREMENTAL), sáu package con chạy nối tiếp, `usp_finish_run` chốt SUCCESS và **đẩy LSET = CET**. Nếu có lỗi, nhánh `OnError` đánh dấu FAILED và lưu nội dung lỗi; **LSET giữ nguyên**, nên chạy lại cùng batch sẽ lấy lại đúng cửa sổ dữ liệu.

**`Ingest_Staging`:** mỗi tệp CSV có một Sequence Container gồm ba bước:
1. `SQL Validate`: gọi `usp_validate_source` kiểm tệp đọc được, **dòng tiêu đề đúng tên và thứ tự cột**, tính **SHA-256**. Nếu tệp cùng tên và cùng SHA-256 đã nạp ở batch thành công trước đó thì `skip = 1` và Data Flow không chạy.
2. `DFT`: Flat File Source → Row Count → Derived Column (thêm `source_file`, `source_batch_id`, cờ `in_window`) → OLE DB Destination vào bảng `_load`. Dòng đọc lỗi đi theo Error Output (*Redirect row*) sang `audit.reject_row` cùng nội dung gốc, **không làm dừng cả bảng**.
3. `SQL Swap`: `usp_finish_ingest` đối chiếu Row Count với số dòng trong `_load`, chọn dòng cần lấy, chuyển sang bảng `staging` chính trong một transaction và ghi nhật ký.

Dữ liệu qua bảng `_load` trước để lỗi giữa chừng không làm bảng chính dở dang, và chạy lại cùng batch xóa phần cũ rồi chèn nên không sinh dòng trùng.

**[ẢNH]** Data Flow `DFT orders`.

### 7.4 Nạp tăng dần (Incremental Load)
Dữ liệu Olist là dữ liệu tĩnh, nên nhóm **mô phỏng batch** bằng cách chia tệp theo thời gian (`FULL_001`, `INC_001`, `INC_002`).

| Chế độ | Quy tắc chọn dòng vào staging |
|---|---|
| FULL | Lấy mọi dòng |
| INCREMENTAL | Lấy dòng có `in_window = 1` (mốc thời gian nằm trong `(LSET, CET]`) **hoặc** dòng mới hoặc đổi nội dung so với bản mới nhất của các batch trước (so mã băm SHA-256 của dòng) |

- **LSET** (Last Successful Extract Time) là thời điểm nạp thành công gần nhất; **CET** (Current Extract Time) là mốc của batch hiện tại. Cả hai lưu ở `audit.etl_metadata` cho `orders` (4 mốc: mua, duyệt, giao vận chuyển, khách nhận) và `order_reviews` (thời điểm trả lời).
- **So mã băm** áp cho mọi bảng và bắt được thay đổi không kèm mốc thời gian mới, ví dụ đơn chuyển sang hủy. Ở `INC_001` và `INC_002` cách này bắt thêm 51 và 19 đơn hủy mà cửa sổ LSET/CET không thấy. Các bảng không có cột thời gian (`customers`, `products`, `sellers`) chỉ dùng cách này.
- **Đơn bị ảnh hưởng:** `usp_build_affected_orders` tính danh sách đơn cần nạp lại vào fact (FULL: mọi đơn; INCREMENTAL: đơn có dòng mới hoặc đổi ở các bảng nguồn, hoặc đơn của khách, người bán đổi thông tin).
- LSET chỉ tiến, không lùi, và chỉ được đẩy khi **cả pipeline** thành công.

Kết quả từng lần chạy ghi vào `audit.extract_stat` (số dòng đọc, trong cửa sổ, lấy, không đổi, bị loại).

### 7.5 Biến đổi và nạp kho

**Làm sạch (`Transform_Clean`):** 9 Data Flow, mỗi bảng một cái. Nguồn dùng `ROW_NUMBER` theo `batch_seq` để giữ bản mới nhất của mỗi khóa; Derived Column chuẩn hóa chuỗi; Data Conversion đổi chuỗi sang ngày giờ và số với *Ignore failure* (giá trị sai thành NULL, dòng vẫn giữ); cờ `*_parse_error` ghi lại giá trị không đọc được để phục vụ câu hỏi BQ10. Bảng `geolocation` có hơn một triệu dòng nên chuẩn hóa và bỏ trùng ngay trong SQL: 1.000.163 → 720.460 dòng.

**Nghiệp vụ (`Transform_Business`):**
- `int_order_timeline`: cờ sai thứ tự mốc, đủ điều kiện xét giao, trễ hay đúng hạn, số ngày trễ, số giây từng bước, nhóm kết quả giao (BQ02–BQ05, BQ10).
- `int_order_item_summary`, `int_order_payment_summary`: **Aggregate** gộp dòng hàng và thanh toán về cấp đơn **trước** khi nối vào fact cấp đơn, tránh nhân dòng.
- `int_order_payment_reconciliation`: chênh lệch thanh toán, gắn cờ lệch lớn hơn 0,01 và 1 BRL.
- `int_order_review_representative`: một đánh giá đại diện mỗi đơn (trả lời gần nhất), phục vụ BQ06, BQ07.
- Các phép tính SSIS không có thành phần tương đương (trung vị, xếp hạng, full outer join) viết bằng SQL trong OLE DB Source.

**Dimension (`Load_Dimensions`):**
- Khóa thay thế là cột `IDENTITY`; chỉ **chèn khóa nghiệp vụ mới**, nên khóa đã cấp không bao giờ đổi (kiểm thử T08: 151.323 khóa không đổi).
- Lookup *No Match Output* tách bản ghi mới; Conditional Split + OLE DB Command thực hiện **SCD loại 1** (chỉ ghi đè khi thuộc tính thật sự đổi).
- Dòng Unknown khóa 0; `dim_date` là lịch liên tục với khóa đặc biệt 0 (thiếu), −1 (mốc chưa xảy ra), −2 (ngày lỗi).

**Fact (`Load_Facts`):** chuỗi Lookup đổi khóa nghiệp vụ thành khóa thay thế, Derived Column tính khóa ngày và measure, rồi ghi vào bảng stage. `usp_merge_facts` chạy `MERGE` **trong một transaction**: đơn đã có thì cập nhật khi nội dung đổi, đơn mới thì chèn, dòng hàng không còn thì xóa. Cách stage + MERGE (thay cho TRUNCATE rồi nạp lại) chỉ xử lý phần bị ảnh hưởng, kho không có lúc trống hay dở dang, chạy lại cho cùng kết quả, và đúng với `fact_order_experience` dạng **accumulating snapshot** (một đơn một dòng, cập nhật khi đơn có thêm mốc giao hoặc đánh giá).

### 7.6 Kiểm thử và nhật ký

`Test_DW` gọi `audit.usp_check_dw`; kiểm tra mức ERROR không đạt thì package đỏ và `Master` ghi FAILED. Kết quả ghi vào `audit.etl_step_log` (`step = 'test'`).

| Mã | Mức | Kiểm tra |
|---|---|---|
| T02a, T02b | ERROR | Fact có đúng số đơn và số dòng hàng của tầng làm sạch (không mất, không nhân dòng) |
| T03a, T03b | ERROR | Đủ khóa ngày 0/−1/−2 và dòng Unknown ở mọi dimension |
| T04a, T04b | ERROR | Mọi khóa ngoại của fact có trong dimension |
| T05a, T05b | ERROR | Trễ + đúng hạn = đủ điều kiện; các cờ đếm nhất quán |
| T06, T07 | ERROR | Thời gian không âm, tổng 3 bước khớp tổng thời gian giao; điểm đánh giá thuộc 1–5 |
| T08 | ERROR | Khóa thay thế không đổi qua các lần nạp |
| T09, T10 | ERROR | Đối chiếu trích xuất: đọc = lấy + không đổi; số dòng staging khớp |
| T11, T12, T14 | ERROR | Khóa không trùng, cột bắt buộc không trống, giá trị hợp lệ |
| T13 | WARN | Đơn lệch thanh toán: 303 đơn (cảnh báo có chủ đích, chỉ gắn cờ) |
| T15, T16 | WARN | Đơn không tìm thấy khách; dòng bị loại vào `reject_row` |

**Bảng audit:** `etl_batch` (chế độ, trạng thái RUNNING → INGESTED → SUCCESS/FAILED), `etl_run` (mỗi lần chạy, cột `attempt` tăng khi chạy lại, nội dung lỗi), `etl_step_log`, `source_manifest` (SHA-256, số dòng, danh sách cột từng tệp), `etl_metadata` (LSET/CET), `extract_stat`, `reject_row`, `dim_key_snapshot`.

### 7.7 Kết quả chạy thật

Chạy trên Visual Studio, kiểm tra bằng `check.cmd` sau mỗi batch:

| Batch | Chế độ | Số đơn | Đơn đã giao | Tỷ lệ trễ | LSET (orders) |
|---|---|---|---|---|---|
| `FULL_001` | FULL | 45.430 | 41.199 | 4,28% | 2017-12-31 23:59:59 |
| `INC_001` | INCREMENTAL | 73.577 | 68.320 | 7,24% | 2018-04-30 23:59:59 |
| `INC_002` | INCREMENTAL | 99.441 | 96.478 | 6,77% | 2018-10-29 12:27:35 |

Sau `INC_002`: 112.650 dòng hàng; tiền hàng 13.591.643,70 BRL; điểm đánh giá trung bình 4,09; 303 đơn lệch thanh toán (T13). Kho nạp tăng dần qua ba batch **giống từng dòng** với kho nạp toàn bộ một lần.

**Kiểm chứng độ tin cậy** (ghi trong `docs/Mo_ta_SSIS.md`):
- **Chạy lại không trùng:** chạy lại `INC_002`, 9/9 tệp bị bỏ qua; so 363.414 dòng của kho trước và sau, khác 0.
- **Phục hồi khi lỗi:** cố ý làm hỏng bảng stage, `INC_003` FAILED ở `Load_Facts` và LSET giữ nguyên; sửa rồi chạy lại thì SUCCESS, kho không đổi.
- **Dòng lỗi:** dòng hỏng được ghi vào `audit.reject_row` cùng lý do, phần dữ liệu tốt vẫn được xử lý.

**[ẢNH]** tab Progress sau khi chạy `Master`; kết quả `check.cmd` ĐẠT; `SELECT * FROM audit.etl_metadata`; `audit.etl_step_log` của lần chạy cuối.

### 7.8 Hạn chế
- Không có SCD loại 2 (thuộc tính dimension bị ghi đè).
- Tầng Transform tính lại toàn bộ mỗi lần; chỉ dimension và fact nạp tăng dần.
- Package chạy trong Visual Studio, chưa triển khai lên dịch vụ Integration Services (chưa lập lịch tự động).
- Trung vị và P90 tính ở Power BI, không có trong kho.
- Dữ liệu tăng thêm là **mô phỏng** (chia tệp theo thời gian); giả định ghi ở đầu `scripts/make_batches.py`.

### 7.9 Lịch sử phát triển (tùy chọn, giữ ngắn)
Phiên bản đầu của nhóm dùng Mage, DuckDB và dbt (xem lịch sử git trước commit `ebae330`). Sau đó nhóm chuyển sang SSIS và SQL Server, và giảng viên đã chấp nhận thay đổi này. Số liệu của hai bản được đối chiếu với nhau (99.441 đơn, tỷ lệ trễ 6,77%, điểm 4,09). Bạn chỉnh câu này cho khớp lý do thực tế của nhóm khi đổi công cụ.
