# BI-GenAI: hệ thống BI cho dữ liệu thương mại điện tử Olist

Đồ án môn Hệ thống thông tin phục vụ trí tuệ kinh doanh (CSC12107, FIT HCMUS). Hệ thống trả lời ba câu hỏi: **đơn hàng có được giao đúng hạn không, khách phải chờ bao lâu, và đơn giao trễ có bị đánh giá thấp hơn không**.

```
9 file CSV ──► SSIS (Extract → Validate → Load Staging → Transform → Load Dim/Fact → Test) ──► SQL Server OlistDW ──► Power BI ──► AI tóm tắt, giải thích
 data/batches/                     ssis/OlistETL/                                          sql_server/            powerbi/OlistDW.pbip
```

| Công cụ | Dùng để |
|---|---|
| SQL Server 2022/2025 (Developer hoặc Express) | Kho dữ liệu `OlistDW`: các schema `staging`, `intermediate`, `dwh`, `audit` |
| SSIS (Visual Studio 2022 + extension Integration Services) | Toàn bộ ETL: nạp CSV, làm sạch, tính nghiệp vụ, nạp dimension và fact, kiểm thử |
| SSMS | Tạo database, chạy truy vấn kiểm tra |
| Power BI Desktop | Dashboard |
| Python 3.10+ | Tạo dữ liệu batch mô phỏng; chạy phần AI |
| Gemini (Google AI Studio API) | Tóm tắt KPI, trả lời 10 câu hỏi nghiệp vụ, giải thích biến động, hỏi đáp bằng ngôn ngữ tự nhiên (`ai/`) |

Mọi thứ chạy trên **Windows x64**. Hướng dẫn chi tiết từng bước: [docs/huong_dan_SSIS.md](docs/huong_dan_SSIS.md). Thiết kế các package: [docs/Mo_ta_SSIS.md](docs/Mo_ta_SSIS.md).

## Chạy nhanh

1. Cài phần mềm theo [docs/cai-dat-windows.md](docs/cai-dat-windows.md) (làm một lần).
2. Mở PowerShell, tải repo về ổ ngoài `C:\Users`, ví dụ `D:\` (không có ổ D thì dùng `C:\`):
   ```powershell
   cd D:\
   git clone https://github.com/tthoan23/bi-genai.git
   ```
3. Vào thư mục `bi-genai`, **nhấp đúp `setup.cmd`**, chờ đến dòng `6/6 XONG`. Script tự tạo dữ liệu, tạo database và điền tham số. Nếu hiện `[LỖI]`, làm theo dòng đó rồi chạy lại.
4. Mở `ssis\OlistETL\OlistETL.sln` bằng Visual Studio 2022. Nhấp phải **`Master.dtsx`** → **Execute Package**, chờ tick xanh hết rồi bấm **Shift+F5**.
5. **Nhấp đúp `check.cmd`**: phải hiện `KẾT QUẢ: ĐẠT`.
6. Mở **Project.params**, đổi `BatchId` thành `INC_001`, **Ctrl+S**, làm lại bước 4 và 5. Rồi làm tương tự với `INC_002`.
7. Mở `powerbi\OlistDW.pbip`, bấm **Refresh**. Trang AI trống cho đến khi chạy mục 8.

`setup.cmd` sửa `Project.params` và `expressions.tmdl` theo máy của bạn; **đừng commit** hai file này. Các mục 3 đến 5 bên dưới là cách làm tay của cùng những bước trên.

## Mục lục

1. [Cấu trúc thư mục](#1-cấu-trúc-thư-mục)
2. [Cài công cụ (làm một lần)](#2-cài-công-cụ-làm-một-lần)
3. [Lấy mã nguồn và chuẩn bị dữ liệu](#3-lấy-mã-nguồn-và-chuẩn-bị-dữ-liệu)
4. [Tạo database](#4-tạo-database)
5. [Chạy ETL bằng SSIS](#5-chạy-etl-bằng-ssis)
6. [Kho dữ liệu và kết quả đối chiếu](#6-kho-dữ-liệu-và-kết-quả-đối-chiếu)
7. [Dashboard Power BI](#7-dashboard-power-bi)
8. [AI tóm tắt, giải thích và hỏi đáp](#8-ai-tóm-tắt-giải-thích-và-hỏi-đáp)
9. [Tiến độ](#9-tiến-độ)
10. [Xử lý sự cố](#10-xử-lý-sự-cố)
11. [Nguồn dữ liệu](#11-nguồn-dữ-liệu)

## 1. Cấu trúc thư mục

```
bi-genai/
├── data/
│   ├── olist-brazilian-ecommerce.zip   dữ liệu gốc (9 file CSV)
│   ├── seeds/                          bảng tra cứu: trạng thái đơn, nhóm kết quả giao
│   ├── raw/                            bản giải nén (tự tạo, không đưa lên git)
│   └── batches/                        batch mô phỏng FULL_001, INC_001..003 (tự tạo, không đưa lên git)
├── setup.cmd, check.cmd                nhấp đúp để chuẩn bị mọi thứ / kiểm tra kết quả
├── scripts/
│   ├── setup.ps1, check.ps1, common.ps1  mã của setup.cmd và check.cmd
│   ├── make_batches.py                 tạo FULL_001, INC_001, INC_002 từ data/raw
│   └── make_test_batch.py              tạo INC_003 (2 dòng hỏng để kiểm thử xử lý lỗi)
├── sql_server/                         tạo database OlistDW: schema, bảng, thủ tục (chạy theo thứ tự số)
├── ssis/
│   ├── OlistETL/OlistETL.sln           solution SSIS (mở bằng Visual Studio)
│   ├── OlistETL/OlistETL/*.dtsx        7 package: Master, Ingest_Staging, Transform_Clean, Transform_Business,
│   │                                   Load_Dimensions, Load_Facts, Test_DW
│   ├── OlistETL/queries/               câu SQL nguồn của các OLE DB Source
│   └── tools/                          sinh package bằng C# (build.ps1), đăng ký package vào project
├── ai/                                 Generative AI: tóm tắt, giải thích KPI, hỏi đáp (xem ai/README.md)
├── powerbi/                            dashboard dạng PBIP: OlistDW.pbip, .Report (8 trang, định dạng PBIR), .SemanticModel (TMDL)
└── docs/                               hướng dẫn chạy, mô tả thiết kế, cài đặt Windows, chia việc
```

## 2. Cài công cụ (làm một lần)

Cần SQL Server **cài trên máy** (không dùng bản Docker, vì thủ tục nạp đọc CSV theo đường dẫn Windows), SSMS, Visual Studio 2022 kèm extension **SQL Server Integration Services Projects 2022+**, Python, Git và Power BI Desktop.

Cách cài từng công cụ: [docs/cai-dat-windows.md](docs/cai-dat-windows.md).

**Quyền đọc file:** tài khoản dịch vụ SQL Server (ví dụ `NT Service\MSSQL$SQLEXPRESS`) phải đọc được thư mục repo. Nên đặt repo ở ổ khác `C:\Users\...`, ví dụ `D:\bi-genai`.

## 3. Lấy mã nguồn và chuẩn bị dữ liệu

```powershell
git clone https://github.com/tthoan23/bi-genai.git
cd bi-genai
Expand-Archive -Path data\olist-brazilian-ecommerce.zip -DestinationPath data\raw -Force
python scripts\make_batches.py
python scripts\make_test_batch.py
```

**Kiểm tra:** `data\batches` có 4 thư mục `FULL_001`, `INC_001`, `INC_002`, `INC_003`, mỗi thư mục có 9 file CSV và `_cutoff.txt`.

Dữ liệu Olist là dữ liệu tĩnh, nên các batch mô phỏng nguồn thay đổi theo thời gian:

| Batch | Nội dung | Chế độ |
|---|---|---|
| `FULL_001` | Nguồn tại 2017-12-31 | FULL (lần nạp đầu) |
| `INC_001` | Nguồn tại 2018-04-30 | INCREMENTAL |
| `INC_002` | Toàn bộ dữ liệu gốc | INCREMENTAL; kho sau batch này phải bằng nạp toàn bộ |
| `INC_003` | `INC_002` + 2 dòng hỏng trong orders | Kiểm thử dòng lỗi |

## 4. Tạo database

Trong SSMS chạy lần lượt các file trong `sql_server\`, hoặc chạy bằng `sqlcmd` tại thư mục repo (bản Developer: thay `localhost\SQLEXPRESS` bằng `localhost`):

```powershell
$files = '00_database','01_audit','02_staging','04_ingest_helpers','05_transform_tables','06_dwh_tables','07_etl_procs','08_ingest_ssis','09_ai_insight'
foreach ($f in $files) { sqlcmd -S "localhost\SQLEXPRESS" -E -C -b -I -f 65001 -i "sql_server\$f.sql" }
```

**Kiểm tra:** database `OlistDW` có 4 schema `staging`, `intermediate`, `dwh`, `audit`; bảng `dwh.dim_customer` có 1 dòng (Unknown).

`09_ai_insight.sql` tạo bảng lưu kết quả AI (mục 8). `06_dwh_reset.sql` xoá toàn bộ kho; chỉ chạy khi muốn làm lại từ đầu.

## 5. Chạy ETL bằng SSIS

1. Mở `ssis\OlistETL\OlistETL.sln` bằng Visual Studio 2022 (dùng `.sln`, không dùng `.slnx`).
2. Mở **Project.params**, đặt `SqlServerName` (ví dụ `localhost\SQLEXPRESS`), `RawDir` (đường dẫn tuyệt đối tới `data\batches`), `BatchId = FULL_001`. Hoặc đóng VS rồi chạy `python ssis\tools\register_packages.py --server "localhost\SQLEXPRESS"`.
3. Nhấp phải **`Master.dtsx`** → **Execute Package**. Dòng cuối tab Output phải là `... finished: Success`.
4. Lần lượt đổi `BatchId` thành `INC_001`, `INC_002`, lưu và chạy lại `Master.dtsx`.

`Master` tự chọn FULL (lần nạp đầu) hay INCREMENTAL (các lần sau):
- Lấy dữ liệu tăng dần theo **LSET/CET** (`audit.etl_metadata`), kết hợp so mã băm dòng để bắt các đơn đổi trạng thái mà không có mốc thời gian mới.
- File trùng SHA-256 với batch đã nạp thành công thì bỏ qua.
- Dòng lỗi vào `audit.reject_row` thay vì dừng cả bảng. Batch lỗi thì LSET giữ nguyên, chạy lại sẽ phục hồi.

Kịch bản chạy lại không trùng (`INC_002` lần hai), kịch bản lỗi giữa chừng (`INC_003`) và cách làm lại từ đầu (`EXEC audit.usp_reset_all`): xem [docs/huong_dan_SSIS.md](docs/huong_dan_SSIS.md) mục 5.

## 6. Kho dữ liệu và kết quả đối chiếu

Galaxy schema trong schema `dwh`:

| Bảng | Mỗi dòng là | Số dòng sau `INC_002` |
|---|---|---|
| `fact_order_experience` | Một đơn hàng (giao hàng, thời gian chờ, đánh giá), accumulating snapshot | 99.441 |
| `fact_order_item` | Một dòng sản phẩm trong đơn (giá, phí vận chuyển) | 112.650 |
| `dim_date`, `dim_customer`, `dim_geography`, `dim_order_status`, `dim_delivery_outcome`, `dim_product`, `dim_seller` | Ngày, khách, mã bưu chính, trạng thái, nhóm kết quả giao, sản phẩm, người bán | |

Mỗi dimension có một dòng **Unknown** khoá 0; `dim_date` có thêm 3 khoá đặc biệt: 0 (thiếu), -1 (chưa xảy ra), -2 (ngày lỗi).

**Kết quả đúng sau `INC_002`** (bằng nạp toàn bộ một lần):

| Bước | Số đơn trong fact | LSET |
|---|---|---|
| `FULL_001` | 45.430 | 2017-12-31 23:59:59 |
| `INC_001` | 73.577 | 2018-04-30 23:59:59 |
| `INC_002` | 99.441 | 2018-10-29 12:27:35 |

KPI: tỷ lệ trễ **6,77%**, điểm đánh giá trung bình **4,09**, tiền hàng **13.591.643,70 BRL**. Package `Test_DW` chạy 19 kiểm thử tự động và ghi vào `audit.etl_step_log`. Kiểm thử T13 cảnh báo 303 đơn lệch thanh toán; đây là cảnh báo có chủ đích (chỉ gắn cờ, không loại đơn).

```sql
SELECT COUNT(*) AS so_don,
       CAST(100.0 * SUM(late_count) / SUM(delivery_eligible_count) AS decimal(5,2)) AS ty_le_tre,
       CAST(AVG(1.0 * representative_review_score) AS decimal(4,2)) AS diem_tb
FROM dwh.fact_order_experience;
```

## 7. Dashboard Power BI

1. Chạy ETL đến ít nhất `INC_002` (mục 5).
2. Chạy `sql_server/09_ai_insight.sql` (bảng `ai_insight`, `ai_qa_log` của trang AI; chưa chạy AI thì trang 7, 8 trống).
3. Mở `powerbi/OlistDW.pbip` bằng Power BI Desktop (bản từ 2024 trở lên; nếu hỏi thì bật **File → Options → Preview features → Power BI Project (.pbip)**).
4. Tên máy chủ khác `localhost\SQLEXPRESS`: **Transform data → Edit parameters**, sửa `SqlServer` (và `SqlDatabase` nếu cần).
5. Bấm **Refresh**. Sau mỗi batch chạy SUCCESS, refresh lại để cập nhật.

Lưu bằng **File → Save** (giữ dạng .pbip) để git thấy thay đổi theo từng file. Cấu trúc:

| Phần | Nội dung |
|---|---|
| `OlistDW.SemanticModel/definition/tables/` | 2 fact, `dim_date` (chỉ ngày thật), `dim_geography` (khách), `dim_geography_seller` (người bán), `dim_order_status`, `dim_delivery_outcome`, `dim_product`, `dim_seller`; bảng AI `ai_insight`, `ai_cau_hoi`, `ai_giai_thich`, `ai_qa_log` |
| `relationships.tmdl` | Quan hệ theo khoá thay thế; `dim_date` nối theo ngày mua, ngày giao và ngày dự kiến để không hoạt động (dùng `USERELATIONSHIP`) |
| Measure | Trong `fact_order_experience.tmdl` (đơn, trễ, đúng hạn, độ phủ, tỷ trọng đơn trễ, tỷ lệ trễ tháng trước, số ngày chờ TB/trung vị/P90, số ngày trễ, đánh giá, lỗi dữ liệu, các measure `(theo SP/NB)`) và `fact_order_item.tmdl` (tiền hàng, phí vận chuyển; cột tính `Tuyến giao` cùng bang/khác bang) |
| `OlistDW.Report/definition/` | Định dạng PBIR: mỗi trang một thư mục `pages/ReportSectionN/`, mỗi visual một `visual.json`; theme `StaticResources/RegisteredResources/OlistTheme.json`. 8 trang, mỗi trang trả lời một nhóm câu hỏi BQ01..BQ10: Tổng quan; Giao hàng; Đánh giá khách hàng; Danh mục & Người bán; Chất lượng dữ liệu; Chi tiết đơn hàng; AI tóm tắt & giải thích; AI hỏi đáp. Desktop đã chuyển report sang PBIR khi lưu, nên `tools/build_report.py` (sinh `report.json`) chỉ còn là bản gốc ban đầu, không chạy lại |

Bảng câu hỏi nghiệp vụ → trang, số đối chiếu và các bước chỉnh tay (drill-through, định dạng có điều kiện, lưu .pbix): [powerbi/README.md](powerbi/README.md). Chi tiết semantic model: [docs/Mo_ta_SSIS.md](docs/Mo_ta_SSIS.md) mục 3.2.

## 8. AI tóm tắt, giải thích và hỏi đáp

Thư mục `ai/` dùng Gemini (Google AI Studio) để tóm tắt KPI, trả lời 10 câu hỏi nghiệp vụ BQ01..BQ10, giải thích xu hướng và biến động, và trả lời câu hỏi bằng tiếng Việt trên kho `dwh`. AI chỉ được dùng số trong 15 bảng KPI tính sẵn từ kho và phải ghi mã bảng nguồn. Mọi con số AI viết ra được tự động đối chiếu với bảng nguồn; có số sai thì AI được gọi lại một lần để tự sửa, vẫn sai thì bị đánh dấu `⚠`. Prompt áp dụng role prompting, one-shot, few-shot, chain-of-thought có cấu trúc, structured output, prompt chaining và self-correction.

```powershell
py -3.12 -m venv .venv; .venv\Scripts\activate          # Python 3.10-3.13
pip install -r ai\requirements.txt
$env:GEMINI_API_KEY = "..."                     # tạo ở https://aistudio.google.com/apikey
python -m ai.insight --save --out bao_cao_ai.md
python -m ai.ask --show-sql --log "Bang nào có tỷ lệ giao trễ cao nhất?"
```

`--save` ghi kết quả vào `dwh.ai_insight`; Power BI đọc view `dwh.v_ai_insight_latest` để hiện trên dashboard. Cài đặt, cơ chế kiểm chứng và cách đưa lên Power BI: [ai/README.md](ai/README.md).

## 9. Tiến độ

- [x] Khung repo, dữ liệu, database `OlistDW` và các bảng audit
- [x] Mô phỏng batch Full / Incremental (`make_batches.py`, `make_test_batch.py`)
- [x] SSIS: Extract, Validate, Load Staging (`Ingest_Staging`)
- [x] SSIS: Transform (`Transform_Clean`, `Transform_Business`)
- [x] SSIS: Load Dimensions, Load Facts, kiểm thử (`Test_DW`), điều phối (`Master`)
- [x] Full Load lần đầu, Incremental Load các lần sau; chạy lại không trùng; xử lý dòng lỗi
- [x] Dashboard Power BI dạng PBIP: semantic model, measure, 8 trang phủ BQ01..BQ10 (`powerbi/`)
- [x] Định dạng có điều kiện, word wrap, theme, bỏ tiêu đề tiếng Anh thừa (sửa trong `visual.json`)
- [ ] Mở trên Windows, refresh với kho thật, kiểm tra từng trang, lưu `.pbix`
- [x] AI (Gemini): tóm tắt, trả lời BQ01..BQ10, giải thích, hỏi đáp, kiểm chứng và tự sửa số liệu (`ai/`)
- [x] Đã chạy AI trên kho thật (`INC_002`), kết quả lưu ở `docs/ai/`, nhật ký hỏi đáp ở `dwh.ai_qa_log`
- [ ] Refresh Power BI để hiện kết quả AI ở trang 7, 8
- [ ] Dán `docs/noi_dung_chuong_7.md` và `docs/noi_dung_chuong_8_9_10.md` vào Google Doc; quay video theo `docs/loi_thoai_video.md`

## 10. Xử lý sự cố

| Hiện tượng | Cách xử lý |
|---|---|
| `check.cmd` báo geolocation = 0 | `setup.cmd` đã tạo lại bảng trung gian; chạy lại `Master.dtsx` với batch cuối |
| `Load_Dimensions` lỗi ở `seed_...` | File trong `data\seeds` phải xuống dòng kiểu CRLF; lấy lại bằng `git checkout -- data/seeds` |
| Không mở được `.slnx` | Mở `OlistETL.sln` |
| Test Connection lỗi | Sai `SqlServerName`; kiểm tra dịch vụ SQL Server đang chạy (`services.msc`) |
| `Cannot bulk load … does not exist or you don't have file access rights` | Sai `RawDir`, chưa tạo batch (mục 3), hoặc dịch vụ SQL Server không có quyền đọc thư mục repo (mục 2) |
| `Sai tiêu đề file …` | File CSV không đúng cấu trúc; tạo lại bằng `make_batches.py` |
| Một package báo đỏ | Tab **Output** (Debug), tìm dòng `Error:` đầu tiên; xem thêm `audit.etl_run.error_message` |
| Package đứng lâu ở `DFT cln_geolocation` | Bình thường (hơn 1 triệu dòng), chờ thêm |
| Sau khi pull bản mới | Chạy lại `07_etl_procs.sql`, `08_ingest_ssis.sql` (và `05`, `06` nếu có đổi); đóng mở lại solution |
| Power BI không kết nối được | Sửa tham số `SqlServer` (mục 7); kiểm tra đã chạy ETL |
| Refresh báo thiếu `v_ai_insight_latest` | Chạy `sql_server/09_ai_insight.sql` |
| `python -m ai...` báo lỗi ODBC driver | Cài **ODBC Driver 18 for SQL Server** ([ai/README.md](ai/README.md)) |
| AI báo chưa có API key | Đặt `GEMINI_API_KEY` ([ai/README.md](ai/README.md)) |
| `pip install` lỗi khi cài `pyodbc` | Dùng Python 3.10-3.13 cho `.venv` (`py -3.12 -m venv .venv`) |
| `check.cmd`, refresh hoặc `ai.insight` đứng rất lâu; trong SSMS thấy truy vấn chờ `RESOURCE_SEMAPHORE` | SQL Server thiếu bộ nhớ (máy 8 GB đang mở Power BI, trình duyệt). Đóng bớt ứng dụng; nên đặt `EXEC sp_configure 'min server memory (MB)', 1024; RECONFIGURE;` (cần `show advanced options` = 1) |

Các file `.dtsx` được sinh bằng chương trình từ `ssis\tools\BuildOlistEtl.cs`; **sửa tay trong Visual Studio sẽ bị mất** ở lần build sau. Cách build lại: [docs/huong_dan_SSIS.md](docs/huong_dan_SSIS.md) mục 8.

## 11. Nguồn dữ liệu

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), giấy phép CC BY-NC-SA 4.0. Repo giữ nguyên file gốc trong `data/` để mọi người chạy lại được, chỉ dùng cho mục đích học tập. Xem thêm `data/README.md`.
