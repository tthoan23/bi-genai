# Generative AI: tóm tắt, giải thích và hỏi đáp trên kho OlistDW

Phần này đáp ứng mục 3.5 của đề. Mô hình ngôn ngữ là Claude (`claude-opus-5-5`), gọi qua thư viện `anthropic` chính thức.

| Chức năng | Lệnh | Đáp ứng |
|---|---|---|
| Tóm tắt KPI và giải thích xu hướng, biến động | `python -m ai.insight` | AI-generated Summary; giải thích vấn đề trên dashboard |
| Ghi kết quả vào kho để Power BI hiển thị | `python -m ai.insight --save` | Đưa nội dung AI lên dashboard |
| Hỏi đáp bằng ngôn ngữ tự nhiên | `python -m ai.ask "câu hỏi"` | Phần khuyến khích của đề |

## Cách AI bám vào số liệu (kiểm chứng được)

```
SQL Server dwh ──► 8 bảng KPI có mã Q01..Q08 (ai/facts.py) ──► Claude ──► JSON theo schema cố định
                                                                         │
                                       ai/grounding.py: mỗi con số trong câu trả lời phải có trong bảng nguồn
```

- **AI không tự truy vấn khi tóm tắt.** Code chạy sẵn 8 truy vấn KPI (tổng quan, tiền hàng, theo tháng, theo bang, đánh giá theo kết quả giao, thời gian từng bước, top danh mục, trạng thái đơn). Mọi tỷ lệ được tính bằng tử số / mẫu số trong SQL.
- **Mỗi ý phải ghi mã bảng nguồn** (`Q01`, `Q05`...). Kết quả có cấu trúc cố định (structured outputs): `tom_tat`, `giai_thich` (vấn đề, bằng chứng, giải thích, mức độ chắc chắn), `han_che`.
- **Kiểm chứng tự động:** `grounding.py` đọc mọi con số AI viết ra (kiểu Việt Nam: `99.441`, `6,77%`) và so với các ô của bảng nguồn, cho phép sai số làm tròn. Số không khớp, ví dụ số AI tự tính ra, được đánh dấu `⚠` ngay cạnh ý đó và ghi vào cột `unverified_numbers` của `dwh.ai_insight`.
- **Prompt yêu cầu:** chỉ dùng số có trong bảng, không tự tính số mới, phân biệt mối liên hệ với nguyên nhân, ghi rõ giả thuyết và hạn chế.
- Kết quả Markdown có kèm toàn bộ bảng số liệu nguồn ở cuối để người đọc tự đối chiếu.

**Hỏi đáp (`ai.ask`):** Claude viết một câu `SELECT` trên schema `dwh`. `sql_guard.py` chặn mọi thứ không phải một câu SELECT đọc bảng `dwh.*` (không DML/DDL, không `EXEC`, không chú thích, không nhiều câu lệnh). Câu lệnh chạy trong transaction rồi rollback, tối đa 200 dòng. Sau đó Claude trả lời dựa trên bảng kết quả, và câu trả lời cũng được kiểm chứng số như trên.

## Cài đặt (Windows, làm một lần)

1. Python 3.10 trở lên.
2. **Microsoft ODBC Driver 18 for SQL Server** (tải `msodbcsql.msi` từ trang Microsoft). Kiểm tra trong PowerShell: `Get-OdbcDriver -Name "ODBC Driver 18*"`.
3. Tại thư mục repo:
   ```powershell
   python -m venv .venv
   Set-ExecutionPolicy -Scope Process Bypass    # chỉ cho cửa sổ này, để bật được .venv
   .venv\Scripts\activate
   pip install -r ai\requirements.txt
   ```
4. Tạo bảng lưu kết quả AI: `setup.cmd` đã làm sẵn; làm tay thì chạy `sql_server\09_ai_insight.sql` trong SSMS (sau các file 00 đến 08).
5. Đăng nhập Anthropic, một trong hai cách. Cả hai cần tài khoản Claude Console (trả phí theo lượt dùng, khác tài khoản claude.ai):
   - Đã cài công cụ `ant`: chạy `ant auth login`, đăng nhập trên trình duyệt.
   - Chưa có `ant`: tạo API key trong Claude Console, rồi gõ `$env:ANTHROPIC_API_KEY = "..."` trong cửa sổ PowerShell đang dùng.

   Không ghi khoá vào mã nguồn hay file trong repo.

**Biến môi trường (tuỳ chọn):**

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `OLIST_SQL_SERVER` | `localhost\SQLEXPRESS` | Máy chủ SQL (`setup.cmd` tự đặt) |
| `OLIST_SQL_DATABASE` | `OlistDW` | Database |
| `OLIST_SQL_USER`, `OLIST_SQL_PASSWORD` | (trống) | Đăng nhập SQL; bỏ trống thì dùng Windows Authentication |
| `OLIST_AI_MODEL` | `claude-opus-5-5` | Model Claude |

**Nên dùng tài khoản chỉ đọc cho `ai.ask`** (chạy trong SSMS, đổi mật khẩu):

```sql
CREATE LOGIN olist_ai_reader WITH PASSWORD = N'<mật khẩu mạnh>';
USE OlistDW;
CREATE USER olist_ai_reader FOR LOGIN olist_ai_reader;
GRANT SELECT ON SCHEMA::dwh TO olist_ai_reader;
GRANT SELECT ON audit.etl_batch TO olist_ai_reader;
```

Rồi đặt `OLIST_SQL_USER=olist_ai_reader` và `OLIST_SQL_PASSWORD` trước khi chạy `ai.ask`. Lệnh `ai.insight --save` cần thêm quyền ghi vào `dwh.ai_insight`, nên chạy bằng tài khoản Windows của bạn.

## Chạy

Chạy ETL đến ít nhất batch `INC_002` trước (xem README ở thư mục gốc). Mọi lệnh chạy từ thư mục gốc repo.

```powershell
python -m ai.insight --out bao_cao_ai.md      # tóm tắt + giải thích, ghi ra file Markdown
python -m ai.insight --save                   # ghi thêm vào dwh.ai_insight cho Power BI
python -m ai.ask --show-sql "Bang nào có tỷ lệ giao trễ cao nhất?"
python -m ai.ask                              # hỏi liên tục, Enter để thoát
```

Không có SQL Server (ví dụ khi demo trên máy khác): lưu bảng số liệu một lần bằng `--facts-out kpi.json`, sau đó chạy `python -m ai.insight --facts-in kpi.json`. Muốn xem prompt mà không gọi API: thêm `--dry-run`.

**Một số câu hỏi mẫu cho `ai.ask`:**
- Tỷ lệ giao trễ theo từng quý năm 2018?
- Điểm đánh giá trung bình của đơn trễ trên 7 ngày so với đơn đúng hạn?
- 5 danh mục có tỷ lệ trễ cao nhất trong các danh mục có trên 1.000 đơn?
- Số ngày vận chuyển trung bình của các đơn giao tới RJ?

## Hiển thị trên Power BI

Bảng `ai_insight` trong `powerbi/OlistDW.pbip` đã đọc sẵn view `dwh.v_ai_insight_latest` (chỉ lần chạy mới nhất). Trang **4. AI tóm tắt** hiện `section`, `title`, `content`, `evidence`, `confidence` và `unverified_numbers`, để người xem biết ý nào đã được đối chiếu với số liệu.

Sau mỗi batch ETL: chạy `python -m ai.insight --save` rồi **Refresh** Power BI.

## Kiểm thử

Không cần SQL Server, không gọi API (Claude và database được giả lập):

```powershell
python -m unittest discover -s ai/tests -t .
```

Kiểm tra: đọc số kiểu Việt Nam, phát hiện số không có trong nguồn, chặn SQL nguy hiểm, schema JSON chặt, và luồng `insight` / `ask` từ đầu đến cuối.

## Cấu trúc

| File | Vai trò |
|---|---|
| `facts.py` | 8 truy vấn KPI (Q01..Q08) |
| `insight.py` | Prompt, schema, kiểm chứng, xuất Markdown, ghi `dwh.ai_insight` |
| `ask.py` | Hỏi đáp: sinh SQL, chạy, trả lời |
| `sql_guard.py` | Chặn SQL không an toàn |
| `grounding.py` | Đọc số trong câu trả lời và đối chiếu với nguồn |
| `llm.py` | Gọi Claude (structured outputs, xử lý lỗi, refusal, fallback) |
| `db.py` | Kết nối SQL Server qua ODBC |
