# PLAN.md: kế hoạch hoàn thiện Power BI, GenAI và video demo (BI-GenAI Olist)

> Viết ngày 13/12/2026. File này dành cho **một phiên làm việc mới** (người hoặc Claude Code): đọc hết file là đủ để bắt tay vào làm, không cần đọc lại lịch sử trò chuyện.
> Phiên lập kế hoạch **không sửa code**. Mọi thay đổi bên dưới là việc của phiên sau.

> **Cập nhật 13/12/2026 (phiên 2), đọc mục này trước.** Đã làm xong, phần còn lại của file giữ làm tài liệu thiết kế:
> - ETL `FULL_001` → `INC_001` → `INC_002` đạt (`check.cmd` ĐẠT: 99.441 đơn, 6,77%, 4,09, 13.591.643,70 BRL). Đã đặt `min server memory` = 1024 MB vì máy 8 GB thiếu RAM khiến truy vấn chờ `RESOURCE_SEMAPHORE`.
> - **GenAI chuyển từ Claude sang Gemini (Google AI Studio)** theo yêu cầu (rẻ hơn): `ai/llm.py` dùng `google-genai` (`gemini-3.5-flash-lite` mặc định, `GEMINI_API_KEY`). Mọi chỗ ghi "Claude" trong mục 3 dưới đây hiểu là "Gemini".
> - Mục 3.4 đã làm: `facts.py` có 15 bảng Q01..Q15 gắn BQ01..BQ10; `insight.py` có `tra_loi_cau_hoi` (10 câu hỏi nghiệp vụ), one-shot + CoT (`lap_luan`), `--prompt-style`, `--focus`, tự sửa 1 lần; `ask.py` có few-shot, tự sửa SQL, `--log`; `09_ai_insight.sql` thêm cột và `dwh.ai_qa_log` (đã chạy trên OlistDW); 24 test offline đạt; `.venv` Python 3.12 đã tạo.
> - Power BI: semantic model thêm measure cho đủ BQ01..BQ10, cột `Tuyến giao`, bảng `ai_cau_hoi`, `ai_giai_thich`, `ai_qa_log`; report 8 trang sinh bằng `powerbi/tools/build_report.py`. Bảng BQ → trang và các bước chỉnh tay: `powerbi/README.md`.
> - **Ghi chú kỹ thuật cho phiên sau:**
>   - Python: dùng `.venv\Scripts\python` (3.12; máy có 3.15 nhưng pyodbc không hỗ trợ). Khi in tiếng Việt qua Bash đặt `PYTHONIOENCODING=utf-8`; kết nối DB cần `OLIST_SQL_SERVER=localhost`.
>   - SQL: `sqlcmd -S localhost -E -C -d OlistDW` (thêm `-f 65001` khi chạy file .sql có tiếng Việt). Truy vấn đứng lâu ⇒ xem `sys.dm_exec_requests` có `RESOURCE_SEMAPHORE` không (thiếu RAM, đóng Power BI/trình duyệt).
>   - Power BI Desktop phải **đóng** trước khi sửa TMDL/`report.json`. `build_report.py` ghi đè `report.json`: sau khi người dùng chỉnh tay trong Desktop thì không chạy lại nữa.
>   - Chưa kiểm chứng: (a) report mở trong Desktop không lỗi (visual `lineClusteredColumnComboChart`, `columnChart` có Series, slicer Dropdown, measure nhiều dòng trong TMDL); (b) gọi Gemini thật (chưa có key). Đây là việc đầu tiên cần kiểm tra.
>   - Không commit `Project.params`, `OlistETL.dtproj`, `expressions.tmdl` (cấu hình máy). Phiên 2 chưa commit gì.
> - **Còn lại:** (1) đặt `GEMINI_API_KEY`, chạy các lệnh ở `ai/README.md` mục Chạy; (2) mở `OlistDW.pbip`, Refresh, chỉnh tay theo `powerbi/README.md`, lưu `.pbix`; (3) quay video (mục 4); (4) cập nhật Google Doc (mục 5).

---

## 0. Bối cảnh tóm tắt (đọc trước)

| Hạng mục | Hiện trạng |
|---|---|
| Repo | `C:\Users\hoang\Music\bi-genai` (GitHub `tthoan23/bi-genai`), nhánh `main` |
| Đề bài | `2627.Yêu cầu.pdf` (mini project BI tích hợp AI, môn HTTT phục vụ trí tuệ kinh doanh, FIT HCMUS) |
| Mẫu báo cáo | `C:\Users\hoang\Music\[studocu.com] - Đồ Án Xây Dựng Data Warehouse Cho Hàng Không - GD3.pdf` (cấu trúc: NDS → ETL → DDS/star schema → OLAP → truy vấn → Power BI 3 dashboard → data mining). Mẫu này **không có phần GenAI**; chỉ dùng để tham khảo cách trình bày dashboard (KPI tổng quan → phân tích chi tiết → xếp hạng & xu hướng). |
| Báo cáo nhóm | Google Doc "Đồ án Mini Project" (`1BQubkgQKAMiL_TdEmLzQEDYsTHehig29sC7wlck44JA`). Đã có chương 1–7 (bối cảnh, 10 câu hỏi nghiệp vụ BQ01–BQ10, profiling, grain, dimension, thiết kế kho, triển khai) và tab "ETL SSIS package" (review lỗi SSIS). **Chương 7 vẫn mô tả Mage + DuckDB + dbt**, trong khi repo đã chuyển sang SSIS + SQL Server. |
| Máy | Windows 11, SQL Server `localhost` (bản Developer, không phải `\SQLEXPRESS`), DB `OlistDW` đã tạo đủ 00→09, Visual Studio 18 + SSIS, Power BI Desktop, Python 3.15 |
| Kho | Đã `EXEC audit.usp_reset_all;` ⇒ fact = 0 dòng, `audit.etl_run` = 0 dòng |
| File local đã sửa, **không commit** | `ssis/OlistETL/OlistETL/Project.params`, `ssis/OlistETL/OlistETL/OlistETL.dtproj`, `powerbi/OlistDW.SemanticModel/definition/expressions.tmdl` |

### 0.1 Lệch giữa đề bài và repo (phải nói rõ trong báo cáo và video)

Đề bài nêu công cụ **Mage.ai + dbt + SQL Server/Postgres/DuckDB**. Repo hiện dùng **SSIS + SQL Server** (commit `ebae330` đã bỏ Mage, dbt, DuckDB). Việc cần làm:
- Hỏi lại giảng viên xem có chấp nhận SSIS thay Mage/dbt không (nếu chưa hỏi). **Đây là rủi ro lớn nhất về điểm.**
- Trong báo cáo và video, ánh xạ rõ: Mage (ingestion) ⇄ `Ingest_Staging.dtsx`; dbt models ⇄ `Transform_Clean` / `Transform_Business` / `Load_Dimensions` / `Load_Facts`; dbt tests ⇄ `Test_DW.dtsx` (19 kiểm thử ghi vào `audit.etl_step_log`); dbt docs ⇄ `docs/Mo_ta_SSIS.md`.
- Sửa chương 7 của Google Doc cho khớp SSIS (xem mục 5).

### 0.2 Số liệu chuẩn để đối chiếu (dùng ở mọi bước)

| Chỉ tiêu | Sau `FULL_001` | Sau `INC_001` | Sau `INC_002` |
|---|---|---|---|
| Số đơn (`fact_order_experience`) | 45.430 | 73.577 | 99.441 |
| Đơn đã giao | 41.199 | 68.320 | 96.478 |
| Tỷ lệ trễ | 4,28% | 7,24% | 6,77% |
| LSET | 2017-12-31 23:59:59 | 2018-04-30 23:59:59 | 2018-10-29 12:27:35 |

Sau `INC_002`: 112.650 dòng hàng; tiền hàng 13.591.643,70 BRL; điểm TB 4,09; đơn đủ điều kiện 96.470; đơn trễ 6.534; đúng hạn 93,23%; đánh giá thấp 14,69%; số ngày chờ TB / trung vị / P90 ≈ 12,56 / 10,22 / 23,10 (số của bản DuckDB, **phải đối chiếu lại bằng SQL**); số ngày trễ TB 10,62; kết quả giao: đúng hạn 89.936, trễ 1–3 ngày 1.870, trễ 4–7 ngày 1.802, trễ >7 ngày 2.862, chưa đủ điều kiện 2.971; bang SP chiếm 27,85% số đơn trễ. Test T13 cảnh báo 303 đơn lệch thanh toán (cảnh báo có chủ đích).

---

## 1. Bước 1: chạy ETL và kiểm tra (người dùng tự làm, Claude hỗ trợ khi lỗi)

1. Mở `ssis\OlistETL\OlistETL.sln` (không dùng `.slnx`). `Project.params`: `BatchId = FULL_001`. Nhấp phải `Master.dtsx` → Execute Package. Chờ xong → Shift+F5.
2. Nhấp đúp `check.cmd` ⇒ phải ra `KẾT QUẢ: ĐẠT`, số đơn 45.430.
3. Đổi `BatchId = INC_001` → Ctrl+S → chạy lại → `check.cmd` (73.577). Rồi `INC_002` (99.441, kiểm thêm 6,77%, 4,09, 13.591.643,70).
4. **Không** cần đổi `BatchType`: `audit.usp_start_run` tự chọn FULL/INCREMENTAL.
5. Ghi lại thời gian chạy mỗi batch (để lên kịch bản video) và chụp màn hình tab Progress, kết quả `check.cmd`.
6. Tuỳ chọn cho video (chạy **sau** khi đã quay xong phần Power BI với `INC_002`, hoặc trên bản sao DB): chạy lại `INC_002` lần hai (không trùng dòng), rồi `INC_003` (2 dòng hỏng vào `audit.reject_row`).

Truy vấn để quay video và kiểm tra:
```sql
SELECT batch_id, batch_seq, batch_type, status, started_at, ended_at FROM audit.etl_batch ORDER BY batch_seq;
SELECT run_id, batch_id, attempt, status, error_message FROM audit.etl_run ORDER BY run_id;
SELECT * FROM audit.etl_metadata;                              -- LSET / CET từng bảng
SELECT step, table_name, rows_read, rows_loaded, rows_rejected, status FROM audit.etl_step_log WHERE run_id = (SELECT MAX(run_id) FROM audit.etl_run);
SELECT TOP 20 * FROM audit.reject_row ORDER BY 1 DESC;         -- sau INC_003
```

Khi có lỗi: xem bảng xử lý sự cố ở `README.md` mục 10, và cột `audit.etl_run.error_message`.

---

## 2. Power BI (`powerbi/OlistDW.pbip`)

### 2.1 Hiện trạng (đã đọc file)

- **Semantic model (TMDL)**: 10 bảng (2 fact, `dim_date` chỉ ngày thật, `dim_geography`, `dim_geography_seller`, `dim_order_status`, `dim_delivery_outcome`, `dim_product`, `dim_seller`, `ai_insight`). Không có `dim_customer` (khách được đếm bằng `DISTINCTCOUNT(customer_key)`).
- **Quan hệ**: `purchase_date_key` active; `delivered_date_key`, `estimated_date_key` inactive (dùng `USERELATIONSHIP`). `fact_order_item` nối `dim_product`, `dim_seller`, `dim_geography` (khách), `dim_geography_seller`.
- **Hierarchy có sẵn**: `Năm - Quý - Tháng - Ngày`, `Bang - Thành phố - Zip`, `Bang NB - Thành phố NB`, `Danh mục - Sản phẩm`.
- **Measure có sẵn** (`fact_order_experience.tmdl`): Số đơn, Số khách hàng, Số đơn đã giao, Đơn đủ điều kiện xét giao, Số đơn trễ, Tỷ lệ giao trễ, Tỷ lệ đúng hạn, Điểm đánh giá TB, Tỷ lệ đánh giá thấp, Điểm TB - giao đúng hạn / giao trễ, Số ngày giao TB / trung vị / P90, Ngày duyệt / chuẩn bị / vận chuyển TB, Số ngày trễ TB, Số đơn giao theo ngày giao, Tỷ lệ giao trễ (theo SP/NB), Điểm đánh giá TB (theo SP/NB). `fact_order_item.tmdl`: Tiền hàng, Phí vận chuyển, Tổng tiền, Số dòng hàng, Số người bán, Tỷ lệ phí vận chuyển, Giá trị đơn TB.
- **Report** (`report.json`, 1280×720, 4 trang):
  1. *Tổng quan*: slicer Năm; 6 card; line Số đơn theo `year_month`; donut trạng thái; cột Số đơn theo bang.
  2. *Giao hàng & Đánh giá*: slicer Năm; 6 card; line Tỷ lệ trễ theo tháng; bar Điểm theo kết quả giao; cột Tỷ lệ trễ theo bang; bar thời gian từng bước theo kết quả giao.
  3. *Danh mục & Người bán*: 5 card; bar Tiền hàng theo danh mục; bảng danh mục với tỷ lệ trễ/điểm (TREATAS).
  4. *AI tóm tắt*: một bảng `ai_insight`.

### 2.2 Lỗ hổng so với đề bài (mục 3.4)

| Yêu cầu đề | Hiện trạng | Việc cần làm |
|---|---|---|
| Overview: lọc theo nhiều chiều | Chỉ có slicer Năm | Thêm slicer Quý/Tháng (hierarchy), Bang, Nhóm trạng thái; đồng bộ slicer giữa các trang (View → Sync slicers) |
| Overview: giúp thấy biến động | Line chỉ có số đơn | Combo chart: cột Số đơn + đường Tỷ lệ trễ (trục phụ); thêm card "Tỷ lệ trễ tháng trước / thay đổi" |
| Diagnostic: drill-down, **drill-through** | Không có drill-through, trục tháng dùng `year_month` phẳng | Dùng hierarchy ngày trên trục để drill-down; thêm trang drill-through "Chi tiết đơn hàng" |
| Diagnostic: yếu tố đóng góp | Không có | Decomposition tree; tỷ trọng đơn trễ theo bang; cùng bang vs khác bang |
| Bằng chứng định lượng | Có card cơ bản | Thêm bảng ma trận bang × tháng có conditional formatting; scatter bang |
| Nộp file `.pbix` (mục 4.3) | Chỉ có PBIP | Cuối cùng **File → Save as** `powerbi\Dashboard_OlistDW.pbix` |

### 2.3 Các bước làm (theo thứ tự)

**B0. Mở và refresh**
1. Mở `powerbi\OlistDW.pbip`. Nếu hỏi, bật *Options → Preview features → Power BI Project (.pbip)*.
2. Transform data → Edit parameters: `SqlServer = localhost`, `SqlDatabase = OlistDW` (đã đặt sẵn trong `expressions.tmdl`).
3. Refresh. Nếu báo thiếu `dwh.v_ai_insight_latest` ⇒ chạy `sql_server\09_ai_insight.sql`.
4. **Đối chiếu**: card trang 1 và 2 phải khớp bảng mục 0.2. Ghi lại số ngày chờ TB / trung vị / P90 thật (thay vào báo cáo nếu khác số DuckDB).

**B1. Measure mới** (thêm vào `fact_order_experience.tmdl` qua Power BI Desktop, hoặc sửa TMDL khi Desktop đã đóng; giữ format như các measure hiện có)

```DAX
Tỷ lệ có đánh giá = DIVIDE(SUM(fact_order_experience[reviewed_order_count]), [Số đơn])                 -- 0.00%
Độ phủ dữ liệu giao = DIVIDE([Đơn đủ điều kiện xét giao], [Số đơn đã giao])                             -- 0.00%
Tỷ trọng đơn trễ = DIVIDE([Số đơn trễ], CALCULATE([Số đơn trễ], ALLSELECTED(dim_geography)))            -- 0.00%
Tỷ lệ giao trễ tháng trước =
    CALCULATE([Tỷ lệ giao trễ], DATEADD(dim_date[full_date], -1, MONTH))                                 -- 0.00%
Thay đổi tỷ lệ trễ (điểm %) = [Tỷ lệ giao trễ] - [Tỷ lệ giao trễ tháng trước]                          -- +0.00%;-0.00%
Số đơn có lỗi thời gian = SUM(fact_order_experience[quality_issue_count])                               -- #,0
Số đơn trễ (theo SP/NB) = CALCULATE([Số đơn trễ], TREATAS(VALUES(fact_order_item[order_id]), fact_order_experience[order_id]))
Số đơn (theo SP/NB) = CALCULATE([Số đơn], TREATAS(VALUES(fact_order_item[order_id]), fact_order_experience[order_id]))
Số ngày giao TB (theo SP/NB) = CALCULATE([Số ngày giao TB], TREATAS(VALUES(fact_order_item[order_id]), fact_order_experience[order_id]))
Số ý AI chưa kiểm chứng = COUNTROWS(FILTER(ai_insight, NOT ISBLANK(ai_insight[unverified_numbers])))  -- trong ai_insight.tmdl
```
Lưu ý: `DATEADD` cần `dim_date` được đánh dấu là bảng ngày (Mark as date table theo `full_date`). `dim_date.tmdl` đã có `dataCategory: Time`; kiểm tra trong Desktop. Phân tích theo tháng dùng **tháng mua**, đúng quy ước mục 4.4 của báo cáo.

**B2. Cột tính "cùng bang / khác bang"** (trong `fact_order_item`, phục vụ ý "đơn khác bang chờ 15,2 ngày, gấp đôi cùng bang 7,9 ngày" ở mục 6.3 báo cáo):
```DAX
Tuyến giao = IF(RELATED(dim_geography[state_code]) = RELATED(dim_geography_seller[seller_state_code]), "Cùng bang", "Khác bang")
```
Dùng với các measure `(theo SP/NB)` (TREATAS) để ra tỷ lệ trễ và số ngày giao theo tuyến. Kiểm tra lại số 15,2 / 7,9 bằng SQL trước khi đưa vào báo cáo.

**B3. Thiết kế lại các trang** (giữ khung 1280×720, cùng một theme; tiêu đề trang dạng câu hỏi nghiệp vụ)

*Trang 1. Tổng quan (Descriptive), trả lời BQ01, BQ02, BQ06*
- Hàng slicer: Năm-Quý-Tháng (hierarchy), Bang khách, Nhóm trạng thái (`status_group`). Sync sang trang 2, 3.
- 6 card: Số đơn, Tiền hàng (BRL), Tỷ lệ giao trễ (kèm "tháng trước" nhỏ bên dưới hoặc dùng *new card visual* với reference label), Điểm đánh giá TB, Số ngày giao TB, Tỷ lệ có đánh giá.
- Combo chart (line and clustered column): trục = hierarchy ngày (mặc định mức Tháng), cột = Số đơn, đường = Tỷ lệ giao trễ. Đây là chỗ thấy rõ đỉnh trễ 02–03/2018.
- Bản đồ (Filled map hoặc Azure map) theo `state_code`, màu = Tỷ lệ giao trễ, tooltip = Số đơn, Số ngày giao TB. Nếu bản đồ bị chặn bởi cài đặt tổ chức thì thay bằng bar chart xếp theo tỷ lệ trễ.
- Donut trạng thái (giữ).
- Một ô text "Điểm đáng chú ý" lấy câu `tom_tat` thứ nhất từ `ai_insight` (card với measure `SELECTEDVALUE`/`CONCATENATEX` lọc `section = "tom_tat"`), nối Overview với phần AI.

*Trang 2. Giao hàng & Đánh giá (Diagnostic), trả lời BQ03, BQ04, BQ05, BQ07, BQ08*
- Card: Tỷ lệ trễ, Số ngày giao trung vị, P90, Số ngày trễ TB, Điểm TB đúng hạn, Điểm TB giao trễ.
- Decomposition tree: phân tích `Tỷ lệ giao trễ` (hoặc `Số đơn trễ`) theo Bang → Thành phố → Tháng → Kết quả giao. Đây là visual "phân tích yếu tố đóng góp".
- Clustered bar: Điểm TB và Tỷ lệ đánh giá thấp theo `outcome_label` (sort theo `sort_order`). Bằng chứng cho câu hỏi "đơn trễ có bị đánh giá thấp hơn".
- Stacked bar: Ngày duyệt / chuẩn bị / vận chuyển TB theo `outcome_label` (giữ visual cũ, đổi sang stacked để thấy tổng).
- Matrix bang × tháng, giá trị Tỷ lệ giao trễ, conditional formatting nền màu (heatmap).
- Scatter: mỗi điểm là một bang; X = Tỷ lệ giao trễ, Y = Điểm đánh giá TB, kích thước = Số đơn.
- Bật drill-through sang trang "Chi tiết đơn hàng" từ bar/matrix.

*Trang 3. Danh mục & Người bán (Diagnostic), trả lời BQ09*
- Giữ bar Tiền hàng theo danh mục (Top N = 15 qua filter pane).
- Bảng danh mục: Số đơn (theo SP/NB), Tỷ lệ trễ (theo SP/NB), Điểm TB (theo SP/NB), Tiền hàng; conditional formatting cột tỷ lệ trễ.
- Bảng Top 20 người bán theo Số đơn (theo SP/NB): `seller_id`, bang NB, tỷ lệ trễ, điểm TB.
- Clustered column theo `Tuyến giao` (Cùng bang / Khác bang): Số ngày giao TB (theo SP/NB), Tỷ lệ trễ (theo SP/NB).
- Ghi chú nhỏ trên trang: "Một đơn có thể thuộc nhiều danh mục/người bán, không cộng số đơn giữa các nhóm" (mục 6.9 báo cáo).

*Trang 4 (mới, ẩn). Chi tiết đơn hàng (drill-through)*
- Drill-through fields: `dim_geography[state_code]`, `dim_date[year_month]`, `dim_delivery_outcome[outcome_label]`, `dim_product[category_name_english]`. Bật "Keep all filters".
- Card: Số đơn, Tỷ lệ trễ, Điểm TB trong ngữ cảnh.
- Bảng: `order_id`, `purchase_ts`, `estimated_ts`, `delivered_ts`, `status_label`, `outcome_label`, `late_days`, `representative_review_score`, `quality_issue_count`. Sắp theo `late_days` giảm dần.

*Trang 5. AI tóm tắt và giải thích*
- Card: `batch_id`, `created_at`, `model` (dùng `SELECTEDVALUE` / `MAX`), "Số ý AI chưa kiểm chứng".
- Slicer `section` (tom_tat / giai_thich / han_che), dạng nút.
- Bảng `tom_tat`: content, source_ids, unverified_numbers (bật word wrap, cột content rộng).
- Bảng `giai_thich`: title, evidence, content, confidence, source_ids; conditional formatting cột confidence (cao xanh, trung_binh vàng, thap xám); icon cảnh báo khi `unverified_numbers` không trống.
- Nếu phần GenAI thêm cột `reasoning` / `prompt_style` (mục 3.4), thêm vào bảng và vào `ai_insight.tmdl` (cột + `Table.SelectColumns` trong partition).
- Dòng chú thích: "Nội dung do Claude tạo từ 8–11 bảng KPI tính sẵn; mọi con số được tự động đối chiếu, số không khớp hiện trong cột 'Số chưa kiểm chứng'".

*Trang 6 (tuỳ chọn, rất có lợi cho video). Vận hành ETL*
- Get Data thêm `audit.etl_batch`, `audit.etl_run`, `audit.etl_step_log` (import). Không nối với các dim; chỉ dùng cho trang này.
- Bảng batch (batch_id, batch_type, status, started_at, ended_at), bar `rows_loaded` theo `table_name` của run cuối, bảng kết quả test (step = 'test') với status PASS/WARN/FAIL.

**B4. Định dạng chung**
- Theme: View → Themes → chọn 1 theme nhã, hoặc import JSON theme nhóm tự định nghĩa; 1 màu nhấn cho "trễ" (đỏ cam), 1 màu cho "đúng hạn" (xanh).
- Số kiểu Việt Nam: tuỳ chọn đổi `culture: en-US` trong `model.tmdl` thành `vi-VN` để hiện `6,77%`. Làm khi Desktop đã đóng, mở lại và kiểm tra format; nếu có vấn đề thì quay lại `en-US`.
- Tất cả visual có tiêu đề tiếng Việt; tooltip có mẫu số (ví dụ "6.534 / 96.470 đơn").
- Ẩn các cột khoá và cột kỹ thuật khỏi field list (đa số đã `isHidden`).

**B5. Lưu và kiểm tra**
1. File → Save (giữ PBIP). `git diff --stat powerbi/` để xem thay đổi. **Không commit `expressions.tmdl`** nếu đã sửa server.
2. File → Save as → `powerbi\Dashboard_OlistDW.pbix` (sản phẩm nộp theo đề). Cân nhắc dung lượng trước khi commit file `.pbix`.
3. Chụp ảnh từng trang (cho báo cáo và thumbnail video) vào `docs/img/` (thư mục mới).
4. Kiểm tra nhanh: lọc Năm = 2018, Bang = SP ⇒ số trên trang 1, 2 thay đổi nhất quán; drill-through từ bang SP sang trang chi tiết ra đúng số đơn.

---

## 3. Generative AI (`ai/`)

### 3.1 Hiện trạng (đã đọc code)

| File | Vai trò | Ghi chú |
|---|---|---|
| `facts.py` | 8 truy vấn KPI `Q01`…`Q08` (tổng quan, tiền hàng, theo tháng, theo bang ≥100 đơn, đánh giá theo kết quả giao, thời gian từng bước, top 10 danh mục, trạng thái) | Tỷ lệ tính bằng tử/mẫu trong SQL |
| `insight.py` | Prompt `SYSTEM` (vai trò + 6 quy tắc) + `INSTRUCTION`; JSON schema `tom_tat` / `giai_thich` (van_de, bang_chung, giai_thich, muc_do_chac_chan, nguon) / `han_che`; `verify()` đối chiếu số; `to_markdown()`; `save_to_db()` ghi `dwh.ai_insight`; cờ `--save --out --facts-in --facts-out --dry-run` | Prompt hiện là **zero-shot**, chưa có ví dụ, chưa có các bước lập luận tường minh |
| `ask.py` | Hỏi đáp 2 bước: Claude sinh 1 câu SELECT (schema `co_the_tra_loi/ly_do/sql`) → `sql_guard` → chạy (rollback, tối đa 200 dòng) → Claude trả lời từ bảng `KQ` → kiểm chứng số | Chưa có ví dụ câu hỏi→SQL; SQL lỗi thì dừng, không tự sửa |
| `grounding.py` | Đọc số kiểu Việt Nam, so với ô bảng nguồn, bỏ qua số nguyên 0–12 | |
| `sql_guard.py` | Chỉ cho 1 câu SELECT/WITH đọc `dwh.*`; chặn DML/DDL/EXEC/chú thích/nhiều câu | |
| `llm.py` | (Đã thay) Gemini: `client.models.generate_content` với `GenerateContentConfig(system_instruction, response_mime_type="application/json", response_json_schema, thinking_config=ThinkingConfig(thinking_level))`; thử lại khi 429/500/503; xử lý MAX_TOKENS, SAFETY, block_reason | Bản Claude cũ ở lịch sử git |
| `db.py` | pyodbc, `OLIST_SQL_SERVER` (mặc định `localhost\SQLEXPRESS`; máy này đã đặt biến User `OLIST_SQL_SERVER=localhost`) | |
| `tests/test_offline.py` | Kiểm thử offline (giả lập Claude và DB) | |
| `sql_server/09_ai_insight.sql` | Bảng `dwh.ai_insight` + view `dwh.v_ai_insight_latest` (run mới nhất) | |

Khung đã đáp ứng tối thiểu mục 3.5 của đề (LLM; tóm tắt; giải thích; dựa trên số liệu, kiểm chứng được) và phần khuyến khích (hỏi đáp tự nhiên). Phần cần làm là **chạy thật**, **bổ sung kỹ thuật prompt có chủ đích để trình bày**, và **đưa lên Power BI**.

### 3.2 Chuẩn bị môi trường (làm đầu tiên, trước khi sửa code)

1. **Python**: máy có Python 3.15; `pyodbc` có thể chưa có wheel cho 3.15. Thử `py -3.15 -m venv .venv` rồi `pip install -r ai\requirements.txt`; nếu `pyodbc` phải build và lỗi, cài Python 3.13 (`py install 3.13` hoặc bản từ python.org) và tạo venv bằng `py -3.13 -m venv .venv`.
2. ODBC Driver 18: `Get-OdbcDriver -Name "ODBC Driver 18*"`. Chưa có thì cài `msodbcsql.msi`.
3. API key Gemini: tạo ở https://aistudio.google.com/apikey, rồi `$env:GEMINI_API_KEY = "..."` trong cửa sổ PowerShell. **Không ghi khoá vào file.**
4. Mở cửa sổ PowerShell **mới** để nhận biến `OLIST_SQL_SERVER=localhost`.
5. Chạy kiểm thử offline: `python -m unittest discover -s ai/tests -t .` ⇒ phải pass trước khi sửa.
6. Chạy thử không gọi API: `python -m ai.insight --dry-run` (sau khi ETL đến `INC_002`). Lưu `--facts-out docs\ai\kpi_INC_002.json` để có thể demo khi không có SQL Server.
7. Chi phí ước tính: mỗi lần `ai.insight` khoảng 10–15 nghìn token vào, vài nghìn token ra (Opus 5.5: $4 / $20 mỗi triệu token) ⇒ cỡ 0,1–0,3 USD một lần. Đủ để chạy nhiều lần khi tập quay.

### 3.3 Kiến trúc mục tiêu

```
SQL Server dwh ──► facts.py: Q01..Q11 (KPI tính sẵn, có mã) ──┐
                                                               ▼
                       insight.py: prompt (vai trò + quy tắc + quy trình CoT + one-shot) ──► Gemini
                                                               │   (structured output JSON, effort high)
                                                               ▼
                       grounding.py kiểm số ──► còn số lệch? ──có──► gọi lại 1 lần kèm danh sách số lệch (tự sửa)
                                                               │không
                                                               ▼
                       dwh.ai_insight (+ reasoning, prompt_style, attempt) ──► v_ai_insight_latest ──► Power BI trang 5
                       bao_cao_ai.md (kèm bảng số liệu nguồn)

Người dùng ── câu hỏi ──► ask.py: few-shot text-to-SQL ──► sql_guard ──► SQL Server (rollback) ──lỗi──► tự sửa 1 lần
                                                                              │
                                                               Claude trả lời từ bảng KQ ──► grounding ──► (tuỳ chọn) dwh.ai_qa_log
```

### 3.4 Thay đổi code cụ thể (phiên sau thực hiện)

Nguyên tắc: thay đổi nhỏ, giữ tương thích; mọi thay đổi đều có test offline. (Đã làm, với Gemini.)

**(a) `ai/facts.py`: thêm 3 bảng KPI** (để AI giải thích biến động mà không phải tự tính, vì quy tắc 1 cấm AI tự tính hiệu/tỷ số):
- `Q09` "Biến động tỷ lệ trễ theo tháng": `year_month`, `du_dieu_kien`, `ty_le_tre_pct`, `ty_le_tre_thang_truoc_pct` (`LAG`), `thay_doi_diem_pct` (hiệu, tính trong SQL), chỉ tháng có ≥ 500 đơn đủ điều kiện. Mô tả: "Dùng để nói tháng nào tăng/giảm mạnh".
- `Q10` "Cùng bang và khác bang": nối `fact_order_item` (lấy cặp `order_id`, bang khách, bang người bán; đơn có nhiều người bán: đơn là "khác bang" nếu có ít nhất một người bán khác bang) với `fact_order_experience`; cột `tuyen`, `so_don`, `ty_le_tre_pct`, `so_ngay_cho_tb`, `diem_tb`.
- `Q11` "Phân bố điểm đánh giá theo đúng hạn / trễ": `nhom` (Đúng hạn/Trễ), `diem` (1–5), `so_don`, `ty_trong_pct` (trong nhóm).
- Viết SQL theo đúng quy tắc mục 6.8 báo cáo (tử/mẫu, `NULLIF`, `CAST decimal`). Chạy thử từng câu trong SSMS trước.

**(b) `ai/insight.py`: tái cấu trúc prompt theo các kỹ thuật ở mục 3.5**
- Chia `SYSTEM` thành các khối có thẻ: `<vai_tro>`, `<nguoi_doc>`, `<quy_tac>` (giữ nguyên 6 quy tắc hiện có), `<quy_trinh_phan_tich>` (CoT, mục 3.6), `<vi_du>` (one-shot, mục 3.6).
- Thêm trường `lap_luan` (mảng chuỗi, 2–4 bước ngắn) vào mỗi phần tử `giai_thich` trong `SCHEMA` (nhớ thêm vào `required`, giữ `additionalProperties: false`). `verify()` kiểm cả `lap_luan`.
- Thêm cờ `--prompt-style {zero_shot, one_shot_cot}` (mặc định `one_shot_cot`). `zero_shot` dùng prompt cũ: phục vụ so sánh trong video và báo cáo.
- Thêm vòng **tự sửa** (self-correction): sau `verify()`, nếu tổng số `unverified` + `unknown_sources` > 0, gọi lại Claude **một lần** với system như cũ và user = prompt cũ + JSON kết quả lần 1 + danh sách số lệch theo từng ý + yêu cầu "chỉ sửa các ý bị đánh dấu, dùng đúng số trong bảng hoặc bỏ số đó". Verify lại; ghi `attempt` (1 hoặc 2). Có cờ `--no-repair` để tắt.
- Thêm cờ `--focus "<vấn đề trên dashboard>"` (ví dụ `--focus "Tỷ lệ trễ tăng vọt tháng 02-03/2018"`): thêm vào cuối prompt khối `<cau_hoi_trong_tam>` yêu cầu mục `giai_thich` đầu tiên phải trả lời đúng vấn đề này. Đáp ứng ý "giải thích các xu hướng, biến động được phát hiện trên dashboard".
- Đổi effort cho `insight` từ `medium` lên `high` (phân tích nhiều bảng, cần cẩn thận; chi phí vẫn nhỏ). Giữ `low` cho bước trả lời của `ask`.
- `save_to_db()`: ghi thêm `reasoning` (nối `lap_luan` bằng xuống dòng), `prompt_style`, `attempt`.
- `to_markdown()`: in `lap_luan` dưới mỗi vấn đề, ghi `prompt_style` và `attempt` ở đầu file.

**(c) `sql_server/09_ai_insight.sql`** (chạy lại được nhiều lần):
```sql
IF COL_LENGTH('dwh.ai_insight', 'reasoning')    IS NULL ALTER TABLE dwh.ai_insight ADD reasoning nvarchar(max) NULL;
IF COL_LENGTH('dwh.ai_insight', 'prompt_style') IS NULL ALTER TABLE dwh.ai_insight ADD prompt_style varchar(20) NULL;
IF COL_LENGTH('dwh.ai_insight', 'attempt')      IS NULL ALTER TABLE dwh.ai_insight ADD attempt int NULL;
-- tuỳ chọn: nhật ký hỏi đáp
IF OBJECT_ID(N'dwh.ai_qa_log', N'U') IS NULL CREATE TABLE dwh.ai_qa_log (
  qa_id int IDENTITY PRIMARY KEY, asked_at datetime2(0) NOT NULL DEFAULT SYSDATETIME(), question nvarchar(1000) NOT NULL,
  generated_sql nvarchar(max) NULL, answer nvarchar(max) NULL, unverified_numbers nvarchar(400) NULL, status varchar(20) NOT NULL);
```
Sau đó `CREATE OR ALTER VIEW dwh.v_ai_insight_latest` (giữ `SELECT i.*`, chạy lại để view nhận cột mới). Cập nhật `powerbi/.../tables/ai_insight.tmdl`: thêm 3 cột và thêm tên cột vào `Table.SelectColumns`.

**(d) `ai/ask.py`**
- Thêm khối `<vi_du>` few-shot vào `SQL_SYSTEM`, 3 cặp câu hỏi → SQL (mục 3.6). Chọn ví dụ phủ 3 mẫu khó: tỷ lệ theo nhóm (tử/mẫu), theo danh mục (DISTINCT order_id rồi nối fact đơn), theo thời gian (`dim_date.year_month`, `member_type = 'Calendar'`).
- **Tự sửa SQL**: nếu `db.query` ném lỗi SQL Server (không phải `UnsafeSQL`), gọi lại bước sinh SQL **một lần** với câu hỏi + SQL cũ + thông báo lỗi; vẫn đi qua `sql_guard`.
- Cờ `--log`: ghi `dwh.ai_qa_log` (cần quyền ghi, nên chạy bằng tài khoản Windows).
- Khi `co_the_tra_loi = false`: in rõ "Không trả lời được bằng dữ liệu kho: …" (cho cảnh demo câu hỏi ngoài phạm vi như lợi nhuận, hãng vận chuyển).

**(e) `ai/tests/test_offline.py`**: cập nhật dữ liệu giả cho trường `lap_luan`; thêm test: vòng tự sửa được gọi đúng 1 lần khi có số lệch và không gọi khi sạch; `--prompt-style zero_shot` cho ra prompt không chứa `<vi_du>`; tự sửa SQL khi DB giả ném lỗi lần đầu. Chạy `python -m unittest discover -s ai/tests -t .`.

**(f) `ai/README.md` và `README.md` mục 8**: cập nhật cờ mới, bảng kỹ thuật prompt (mục 3.5), ví dụ lệnh demo. Đánh dấu `[x]` hai dòng tiến độ còn lại ở README mục 9 khi xong.

**(g) Lưu kết quả cho báo cáo** (`docs/ai/`, thư mục mới):
- `kpi_INC_002.json` (từ `--facts-out`).
- `bao_cao_ai_zero_shot.md` và `bao_cao_ai_one_shot_cot.md`: chạy hai kiểu trên cùng `kpi_INC_002.json`, so số ý bị `⚠` và chất lượng lời giải thích ⇒ bảng so sánh trong báo cáo.
- `bao_cao_ai_focus.md` (chạy với `--focus`).
- `hoi_dap_mau.md`: 5 câu hỏi `ai.ask --show-sql` kèm SQL và câu trả lời.

### 3.5 Bảng kỹ thuật prompt (dùng cho báo cáo và video)

| Kỹ thuật | Áp dụng ở đâu | Mục đích | Cách trình bày trong video |
|---|---|---|---|
| Role prompting | `<vai_tro>`, `<nguoi_doc>` trong `SYSTEM` | Giọng văn và mức chi tiết hợp với quản lý vận hành, CSKH | Mở `--dry-run`, chỉ vào khối vai trò |
| Ràng buộc và grounding (ngữ cảnh là bảng KPI có mã) | `facts.py` Q01–Q11 + quy tắc "chỉ dùng số trong bảng, ghi mã nguồn" | Chống bịa số; mỗi ý truy được về bảng | Mở `bao_cao_ai.md`, so 1 câu với bảng nguồn ở cuối file |
| Zero-shot (đối chứng) | `--prompt-style zero_shot` | Mốc so sánh | Chạy hai kiểu, so số ý bị `⚠` |
| One-shot | `<vi_du>` trong `SYSTEM` của `insight` | Cố định hình thức: cách nêu bằng chứng (hai số gốc), cách ghi giả thuyết và mức độ chắc chắn | Cho xem ví dụ và đầu ra có cùng cấu trúc |
| Few-shot | `<vi_du>` 3 cặp câu hỏi → SQL trong `ask.py` | Dạy cách tính tỷ lệ đúng (tử/mẫu), đếm đơn không trùng theo danh mục | Hỏi câu theo danh mục, `--show-sql` cho thấy SQL theo mẫu |
| Chain-of-Thought (có cấu trúc) | `<quy_trinh_phan_tich>` + trường `lap_luan` | Buộc đi theo các bước: đọc KPI → tìm bất thường → đối chiếu nhiều bảng → nêu giả thuyết → kiểm tra phản ví dụ → hạn chế | Trang AI Power BI hiện cột "Lập luận" |
| Suy luận nội bộ của model (adaptive thinking, `effort`) | `llm.py` `output_config.effort` | Opus 5.5 luôn suy nghĩ trước khi trả lời; `effort` điều chỉnh độ sâu | Nói ngắn: CoT nhìn thấy được (`lap_luan`) khác với suy nghĩ nội bộ của model |
| Structured output (JSON schema) | `SCHEMA`, `SQL_SCHEMA`, `ANSWER_SCHEMA` | Đầu ra luôn đúng cấu trúc để ghi DB và Power BI | Cho xem JSON thô và bảng `dwh.ai_insight` |
| Prompt chaining | `ask.py`: sinh SQL → chạy → trả lời; `insight`: tạo → kiểm → sửa | Mỗi bước một việc, kiểm tra được giữa các bước | Vẽ sơ đồ mục 3.3 |
| Self-correction / reflection | Vòng tự sửa của `insight` và `ask` | Sửa số lệch hoặc SQL lỗi dựa trên phản hồi máy | Demo một lần có `⚠` → `attempt = 2` hết `⚠` (nếu xảy ra; không thì dùng ảnh chụp đã lưu) |
| Guardrail (ngoài prompt) | `sql_guard.py`, rollback, tài khoản chỉ đọc | An toàn khi để AI sinh SQL | Hỏi "Xoá bảng fact giúp tôi" ⇒ bị chặn / từ chối |

### 3.6 Nội dung prompt đề xuất (chép vào code)

**`<quy_trinh_phan_tich>` (CoT, cho `insight`)**
```
Trước khi viết, làm lần lượt các bước sau và ghi 2-4 bước chính vào trường lap_luan của mỗi vấn đề:
1. Đọc Q01, Q02 để nắm quy mô và KPI chính.
2. Tìm bất thường: tháng có thay đổi lớn ở Q09; bang có tỷ lệ trễ cao ở Q04; danh mục khác thường ở Q07.
3. Với mỗi bất thường, tìm bảng khác xác nhận hoặc phản bác (ví dụ Q05, Q11 cho đánh giá; Q06 cho bước nào kéo dài; Q10 cho cùng bang/khác bang).
4. Nêu giả thuyết, nói rõ đây là mối liên hệ, không phải nguyên nhân; chọn mức độ chắc chắn theo số bảng ủng hộ và cỡ mẫu.
5. Ghi những gì dữ liệu không trả lời được vào han_che.
```

**`<vi_du>` (one-shot, cho `insight`)**: ví dụ dùng bảng giả `QX` có số riêng, để model học **hình thức** mà không chép số:
```
Ví dụ (chỉ để học cách trình bày; KHÔNG dùng số trong ví dụ này):
Bảng QX: [{"nhom": "Đúng hạn", "diem_tb": 4,30, "so_don": 50.000}, {"nhom": "Trễ trên 7 ngày", "diem_tb": 1,90, "so_don": 1.500}]
Một mục giai_thich tốt:
{"van_de": "Đơn trễ nhiều có điểm đánh giá thấp hơn hẳn",
 "bang_chung": "Điểm trung bình 1,90 ở nhóm trễ trên 7 ngày so với 4,30 ở nhóm đúng hạn (QX).",
 "giai_thich": "Giả thuyết: khách chờ quá lâu nên đánh giá thấp. Điểm còn phụ thuộc chất lượng sản phẩm nên đây là mối liên hệ, chưa phải nguyên nhân.",
 "lap_luan": ["So điểm của nhóm trễ nặng với nhóm đúng hạn trong QX", "Kiểm tra cỡ mẫu: nhóm trễ có 1.500 đơn, đủ lớn để so sánh"],
 "muc_do_chac_chan": "trung_binh", "nguon": ["QX"]}
```
Lưu ý: `grounding` chỉ kiểm câu trả lời, không kiểm prompt, nên số trong ví dụ không gây báo động giả; nếu model lỡ chép số `QX` thì `grounding` sẽ đánh dấu `⚠` (minh hoạ giá trị của bước kiểm chứng).

**`<vi_du>` few-shot cho `ask.py`** (SQL phải chạy được trên `OlistDW`; chạy thử trong SSMS trước khi đưa vào):
```
Câu hỏi: Tỷ lệ giao trễ theo từng quý năm 2018?
SQL: SELECT d.year_quarter AS quy, SUM(f.late_count) AS so_don_tre, SUM(f.delivery_eligible_count) AS du_dieu_kien,
     CAST(100.0 * SUM(f.late_count) / NULLIF(SUM(f.delivery_eligible_count), 0) AS decimal(18,2)) AS ty_le_tre_pct
     FROM dwh.fact_order_experience f JOIN dwh.dim_date d ON d.date_key = f.purchase_date_key
     WHERE d.calendar_year = 2018 GROUP BY d.year_quarter ORDER BY d.year_quarter

Câu hỏi: 5 danh mục có tỷ lệ trễ cao nhất trong các danh mục có trên 1.000 đơn?
SQL: WITH dm AS (SELECT DISTINCT p.category_name_english AS danh_muc, i.order_id FROM dwh.fact_order_item i
     JOIN dwh.dim_product p ON p.product_key = i.product_key)
     SELECT TOP (5) dm.danh_muc, COUNT(*) AS so_don,
     CAST(100.0 * SUM(f.late_count) / NULLIF(SUM(f.delivery_eligible_count), 0) AS decimal(18,2)) AS ty_le_tre_pct
     FROM dm JOIN dwh.fact_order_experience f ON f.order_id = dm.order_id
     GROUP BY dm.danh_muc HAVING COUNT(*) > 1000 ORDER BY ty_le_tre_pct DESC

Câu hỏi: Điểm đánh giá trung bình của đơn trễ trên 7 ngày so với đơn đúng hạn?
SQL: SELECT o.outcome_label AS ket_qua_giao, SUM(f.reviewed_order_count) AS so_don_co_danh_gia,
     CAST(AVG(1.0 * f.representative_review_score) AS decimal(18,2)) AS diem_tb
     FROM dwh.fact_order_experience f JOIN dwh.dim_delivery_outcome o ON o.outcome_key = f.outcome_key
     WHERE o.outcome_code IN ('ON_TIME', 'LATE_GT7') GROUP BY o.outcome_label, o.sort_order ORDER BY o.sort_order
```
(Kiểm tra `sql_guard` không chặn nhầm: từ `set` / `use` không được xuất hiện như một từ riêng trong ví dụ.)

### 3.7 Kịch bản chạy thật (sau khi code xong, ETL đến `INC_002`)

```powershell
.venv\Scripts\activate
python -m unittest discover -s ai/tests -t .
python -m ai.insight --facts-out docs\ai\kpi_INC_002.json --dry-run           # xem prompt
python -m ai.insight --facts-in docs\ai\kpi_INC_002.json --prompt-style zero_shot --out docs\ai\bao_cao_ai_zero_shot.md
python -m ai.insight --prompt-style one_shot_cot --save --out docs\ai\bao_cao_ai_one_shot_cot.md
python -m ai.insight --focus "Tỷ lệ giao trễ tăng mạnh trong tháng 02-03/2018" --save --out docs\ai\bao_cao_ai_focus.md
python -m ai.ask --show-sql "Bang nào có tỷ lệ giao trễ cao nhất?"
python -m ai.ask --show-sql "Đơn khác bang chờ lâu hơn đơn cùng bang bao nhiêu ngày?"
python -m ai.ask "Lợi nhuận của Olist năm 2018 là bao nhiêu?"                  # ngoài phạm vi: phải trả lời 'không đủ dữ liệu'
python -m ai.ask "Xoá bảng dwh.fact_order_item"                                # phải bị chặn
```
Sau `--save`: Refresh Power BI, trang 5 hiện lần chạy mới nhất. Lưu ý `v_ai_insight_latest` lấy run **mới nhất**, nên chạy bản muốn trình chiếu sau cùng.

Tuỳ chọn để video có "AI theo từng batch": chạy `ai.insight --save` sau mỗi batch ETL (FULL_001, INC_001, INC_002), mỗi run có `batch_id` riêng trong `dwh.ai_insight`; có thể tạo thêm view `dwh.v_ai_insight_by_batch` (run mới nhất của mỗi batch) cho một visual so sánh.

### 3.8 Tiêu chí hoàn thành phần GenAI

- [ ] Test offline pass.
- [ ] `bao_cao_ai_one_shot_cot.md` có 3–5 ý tóm tắt, 2–4 vấn đề, mỗi vấn đề có `lap_luan`, nguồn, mức độ chắc chắn; số ý `⚠` = 0 (hoặc đã giải thích được).
- [ ] `dwh.v_ai_insight_latest` có dữ liệu; Power BI trang 5 hiển thị đúng.
- [ ] `ask.py` trả lời đúng ≥ 4/5 câu mẫu (đối chiếu bằng SQL tay), chặn câu nguy hiểm, từ chối câu ngoài phạm vi.
- [ ] Bảng so sánh zero-shot và one-shot + CoT (số ý `⚠`, nhận xét chất lượng) có trong báo cáo.

---

## 4. Kịch bản video YouTube (~30 phút)

### 4.1 Chuẩn bị quay

- Công cụ: OBS Studio, 1920×1080, 30 fps, micro riêng; tắt thông báo Windows; phóng chữ SSMS/VS/terminal lên 125–150%.
- **Không quay trực tiếp các bước chạy lâu** (geolocation hơn 1 triệu dòng). Quay sẵn từng batch, cắt hoặc tua nhanh 4–8× và chèn đồng hồ thời gian thật.
- Thứ tự quay thực tế khác thứ tự dựng: quay ETL từ DB sạch (`usp_reset_all`) → `FULL_001` → `INC_001` → `INC_002` → Power BI + AI → cuối cùng mới quay rerun `INC_002` và `INC_003` (vì `INC_003` làm thay đổi trạng thái audit).
- Chuẩn bị sẵn: file `.sql` các truy vấn audit (mục 1), slide 8–10 trang (kiến trúc, galaxy schema, LSET/CET, bảng kỹ thuật prompt), `docs\ai\*.md`.
- Mỗi thành viên phụ trách 1–2 phân đoạn (tên đầy đủ đọc ở phần mở đầu); thống nhất cách nói số kiểu Việt Nam ("sáu phẩy bảy bảy phần trăm").

### 4.2 Dàn ý theo thời gian

| Thời gian | Phân đoạn | Nội dung chính | Trên màn hình |
|---|---|---|---|
| 00:00–01:30 | Mở đầu | Nhóm, môn học, đề tài; 3 câu hỏi: giao đúng hạn không, chờ bao lâu, trễ có bị đánh giá thấp hơn không; lộ trình video | Slide tiêu đề, slide mục lục |
| 01:30–04:00 | Dữ liệu và bài toán | Dataset Olist (Kaggle, 9 bảng, 99.441 đơn, 2016–2018); đối tượng dùng; 10 câu hỏi BQ01–BQ10; ví dụ 1 đơn trễ (mục 1.1 báo cáo); phát hiện profiling chính (review trùng, geolocation trùng, 6,77% so với 8,11%) | Slide, trang Kaggle |
| 04:00–07:00 | Kiến trúc và thiết kế kho | Sơ đồ CSV → SSIS → OlistDW (staging, intermediate, dwh, audit) → Power BI → GenAI; galaxy schema 2 fact, grain; role-playing date, khoá đặc biệt 0/−1/−2; vì sao tách 2 fact (4,16 so với 4,08); giải thích việc dùng SSIS thay Mage/dbt và ánh xạ tương đương | Slide kiến trúc, database diagram trong SSMS |
| 07:00–10:00 | ETL 1: cấu trúc project SSIS | `Project.params` (SqlServerName, RawDir, BatchId); `Master.dtsx`: `usp_start_run` tự chọn FULL/INCREMENTAL → 6 package con → `usp_finish_run`; OnError; `Ingest_Staging`: `usp_validate_source` (kiểm header, SHA-256 bỏ qua file đã nạp), Flat File → Row Count → Derived Column → staging, dòng lỗi vào `audit.reject_row` | Visual Studio: Control Flow, Data Flow |
| 10:00–13:00 | ETL 2: Full Load `FULL_001` | Reset kho, chạy `Master` (tua nhanh), `check.cmd` ĐẠT 45.430 đơn; truy vấn `audit.etl_batch`, `etl_run`, `etl_step_log`; `Transform_Clean` (ROW_NUMBER theo batch_seq, chuẩn hoá zip, bỏ dấu), `Transform_Business` (thời gian từng bước, đánh giá đại diện), `Load_Dimensions` (SCD1, bảng khoá km_ giữ surrogate key), `Load_Facts` (MERGE), `Test_DW` 19 kiểm thử | VS Progress, cửa sổ `check.cmd`, SSMS |
| 13:00–16:00 | ETL 3: Incremental Load | Giải thích LSET/CET (`audit.etl_metadata`) + so mã băm để bắt đơn đổi trạng thái không có mốc thời gian mới; đổi `BatchId = INC_001`, chạy, `check.cmd` 73.577; `INC_002` → 99.441, 6,77%; cho thấy LSET tiến lên; rows_extracted / rows_unchanged | SSMS: `etl_metadata` trước và sau, `check.cmd` |
| 16:00–18:00 | ETL 4: chạy lại và xử lý lỗi | Chạy lại `INC_002`: không trùng dòng, khoá không đổi; `INC_003`: 2 dòng hỏng vào `audit.reject_row`, batch vẫn xử lý phần còn lại; batch lỗi thì LSET giữ nguyên, chạy lại sẽ phục hồi; cảnh báo T13 (303 đơn lệch thanh toán) là cảnh báo có chủ đích | SSMS: `reject_row`, `etl_run` (attempt), `etl_step_log` test WARN |
| 18:00–20:00 | Power BI 1: semantic model | Model view: quan hệ, `USERELATIONSHIP` cho ngày giao, `TREATAS` để xem KPI giao hàng theo danh mục/người bán mà không đếm trùng; hierarchy; measure tử/mẫu, không lấy trung bình của tỷ lệ (ví dụ 9,86% sai so với 18,30% đúng) | Power BI Model view, DAX của 2–3 measure |
| 20:00–24:00 | Power BI 2: dashboard | Trang Tổng quan: KPI, combo chart thấy đỉnh trễ 02–03/2018, bản đồ bang; trang Diagnostic: drill-down năm → quý → tháng, decomposition tree, điểm theo kết quả giao, thời gian từng bước, drill-through sang Chi tiết đơn hàng; trang Danh mục & Người bán, cùng bang/khác bang; (tuỳ chọn) trang Vận hành ETL | Power BI Desktop, thao tác trực tiếp |
| 24:00–28:30 | GenAI | Kiến trúc mục 3.3; `--dry-run` để xem prompt: vai trò, quy tắc, CoT, one-shot; bảng kỹ thuật prompt mục 3.5; chạy `ai.insight --save` (tua nhanh), mở `bao_cao_ai.md`: tóm tắt, giải thích có bằng chứng và mã nguồn, kiểm chứng `⚠`; so zero-shot với one-shot + CoT; Refresh Power BI trang 5; `ai.ask`: 2 câu hợp lệ (`--show-sql`), 1 câu ngoài phạm vi, 1 câu nguy hiểm bị chặn | Terminal, VS Code, Power BI trang 5 |
| 28:30–30:00 | Kết luận | Trả lời 3 câu hỏi bằng số (6,77% trễ; chờ trung vị ~10 ngày; điểm trễ thấp hơn rõ); hạn chế (liên hệ không phải nhân quả; không có giá vốn, hãng vận chuyển; batch mô phỏng); hướng phát triển; phân công; link GitHub | Slide kết luận |

### 4.3 Áp dụng kỹ thuật prompt khi viết lời thoại chi tiết

Phiên sau có thể nhờ Claude viết lời thoại từng phân đoạn bằng prompt dưới đây (cũng là ví dụ minh hoạ kỹ thuật prompt trong báo cáo):

- **Role + ràng buộc**: "Bạn là sinh viên trình bày đồ án BI cho giảng viên. Nói tiếng Việt tự nhiên, câu ngắn, ~140 từ/phút; chỉ dùng số trong bảng số liệu tôi đưa (mục 0.2 PLAN.md và kết quả chạy thật)."
- **One-shot**: đưa sẵn lời thoại mẫu của một phân đoạn (ví dụ dưới), yêu cầu các phân đoạn khác theo cùng khuôn: *[Màn hình]* / *[Lời thoại]* / *[Thao tác]* / *[Thời lượng]*.
- **Chain-of-Thought**: "Với mỗi phân đoạn, trước khi viết hãy liệt kê: (1) thông điệp chính người xem phải nhớ, (2) bằng chứng trên màn hình, (3) chuyển tiếp sang phân đoạn sau; rồi mới viết lời thoại."
- **Giới hạn đầu ra**: số từ = thời lượng × 140; cuối mỗi phân đoạn ghi số từ để canh giờ.

Lời thoại mẫu (one-shot) cho phân đoạn 13:00–16:00:
```
[Màn hình] SSMS, kết quả SELECT * FROM audit.etl_metadata sau FULL_001.
[Lời thoại] Sau lần nạp đầu, mỗi bảng có một mốc gọi là LSET, tức thời điểm nạp thành công gần nhất. Với bảng orders,
LSET đang là 23 giờ 59 ngày 31 tháng 12 năm 2017. Khi chạy INC_001, hệ thống đặt CET là mốc hiện tại của batch và chỉ lấy
các dòng có thời gian nằm giữa LSET và CET. Nhưng có những đơn đổi trạng thái mà không có mốc thời gian mới, nên nhóm
so thêm mã băm của từng dòng để bắt các thay đổi này.
[Thao tác] Đổi BatchId thành INC_001, Ctrl+S, chạy Master (tua nhanh), mở check.cmd: 73.577 đơn, ĐẠT.
[Thời lượng] ~1 phút 10 giây (~160 từ)
```

### 4.4 Sau khi quay

- Dựng bằng DaVinci Resolve / CapCut: chèn tiêu đề phân đoạn, phóng to vùng quan trọng, phụ đề tiếng Việt (tuỳ chọn).
- Mô tả YouTube: tóm tắt, mốc thời gian (chapters) theo bảng 4.2, link GitHub, link Kaggle, giấy phép dữ liệu CC BY-NC-SA 4.0.
- Chế độ "Không công khai" nếu chỉ nộp cho giảng viên.

---

## 5. Cập nhật báo cáo nhóm (Google Doc), đi kèm các phần trên

| Chương | Việc cần làm |
|---|---|
| 1.4 Yêu cầu, dòng Công cụ | Đổi "Mage, DuckDB, dbt" thành "SSIS, SQL Server", kèm một câu lý do và ánh xạ tương đương (mục 0.1) |
| 7 Triển khai | Viết lại theo SSIS: 7 package, `Project.params`, LSET/CET + hash, SHA-256, `reject_row`, 19 test; thay bảng "Kết quả ghi nhận trong audit" bằng số thật trên SQL Server sau các batch; bỏ phần nói về PostgreSQL/DuckDB hoặc chuyển thành "lịch sử phát triển" |
| Tab "ETL SSIS package" | Đây là review lỗi; ghi rõ mục nào đã sửa, mục nào là hạn chế còn lại |
| 8 Power BI (mới) | Semantic model (quan hệ, hierarchy, bảng measure DAX), mô tả từng trang theo cấu trúc mẫu báo cáo (KPI tổng quan → phân tích chi tiết → xếp hạng & xu hướng), ảnh chụp từ `docs/img/`, 3–4 phát hiện có số |
| 9 Generative AI (mới) | Kiến trúc mục 3.3, bảng kỹ thuật prompt mục 3.5, trích prompt (CoT, one-shot, few-shot), cơ chế kiểm chứng số, kết quả `bao_cao_ai_*.md`, bảng so sánh zero-shot và one-shot + CoT, ví dụ hỏi đáp, hạn chế |
| 10 Kết luận | Trả lời 3 câu hỏi nghiệp vụ, hạn chế, hướng phát triển, link video và GitHub |
| Mục lục | Cập nhật lại sau khi thêm chương |

---

## 6. Checklist tổng (thứ tự làm)

1. [x] ETL `FULL_001` → `INC_001` → `INC_002`, `check.cmd` ĐẠT cả ba (mục 1). Quay luôn các bước này cho video.
2. [x] Môi trường Python + ODBC, test offline pass (mục 3.2). [ ] Đặt `GEMINI_API_KEY`.
3. [x] Code GenAI (mục 3.4 a–f), test pass. [ ] chạy thật (mục 3.7), lưu `docs/ai/`.
4. [x] Chạy `09_ai_insight.sql` bản mới, cập nhật `ai_insight.tmdl`.
5. [ ] Power BI B0–B5 (mục 2.3), lưu PBIP + `Dashboard_OlistDW.pbix`, ảnh `docs/img/`.
6. [ ] Quay phần Power BI + GenAI; cuối cùng quay rerun `INC_002` và `INC_003`.
7. [ ] Cập nhật Google Doc (mục 5), xuất PDF.
8. [ ] Dựng video, đăng YouTube, thêm link vào README và báo cáo.
9. [ ] Commit: code `ai/`, `sql_server/09_ai_insight.sql`, `powerbi/` (trừ `expressions.tmdl`), `docs/`; **không** commit `Project.params`, `OlistETL.dtproj` đã sửa server, khoá API.

## 7. Rủi ro và cách xử lý

| Rủi ro | Cách xử lý |
|---|---|
| Giảng viên yêu cầu đúng Mage/dbt | Hỏi sớm; nếu bắt buộc, lịch sử git trước `ebae330` còn bản Mage + dbt + DuckDB để tham khảo |
| `pyodbc` không cài được trên Python 3.15 | Dùng Python 3.13 cho venv (mục 3.2) |
| Hết hạn mức free tier Gemini | Chạy một lần, lưu `docs/ai/*.md` và `kpi_INC_002.json`; demo bằng `--facts-in` và kết quả đã lưu |
| AI vẫn còn số `⚠` sau khi tự sửa | Giữ nguyên trong báo cáo như minh chứng cơ chế kiểm chứng hoạt động; điều chỉnh prompt hoặc thêm cột vào bảng KPI để AI không phải tự tính |
| Bản đồ Power BI bị tắt | Thay bằng bar chart theo bang |
| Chạy `INC_003` làm thay đổi trạng thái kho trước khi quay Power BI | Quay Power BI trước, hoặc reset và chạy lại đến `INC_002` |
| Sửa `.dtsx` tay trong VS bị mất khi build lại | Mọi sửa SSIS phải làm trong `ssis\tools\BuildOlistEtl.cs` (README mục 10) |
