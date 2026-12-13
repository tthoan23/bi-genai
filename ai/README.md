# Generative AI: tóm tắt, trả lời câu hỏi nghiệp vụ, giải thích và hỏi đáp trên kho OlistDW

Phần này đáp ứng mục 3.5 của đề. Mô hình ngôn ngữ là **Gemini** (Google AI Studio), gọi qua thư viện chính thức `google-genai`. Mặc định dùng `gemini-3.5-flash-lite` (rẻ, có free tier); đổi model bằng biến `OLIST_AI_MODEL`.

| Chức năng | Lệnh | Đáp ứng |
|---|---|---|
| Tóm tắt KPI, trả lời 10 câu hỏi nghiệp vụ BQ01..BQ10, giải thích biến động | `python -m ai.insight` | AI-generated Summary; giải thích vấn đề trên dashboard |
| Giải thích một vấn đề cụ thể trên dashboard | `python -m ai.insight --focus "..."` | Giải thích xu hướng, biến động được phát hiện |
| Ghi kết quả vào kho để Power BI hiển thị | `python -m ai.insight --save` | Đưa nội dung AI lên dashboard (trang 7) |
| Hỏi đáp bằng ngôn ngữ tự nhiên | Giao diện chat: `chat.cmd` (Streamlit, tự ghi log); dòng lệnh: `python -m ai.ask "câu hỏi"` (`--log` để hiện ở trang 8) | Phần khuyến khích của đề |

## Cách AI bám vào số liệu (kiểm chứng được)

```
SQL Server dwh ──► facts.py: 15 bảng KPI Q01..Q15, mỗi bảng gắn câu hỏi BQ01..BQ10 mà nó trả lời
                     │
                     ▼
insight.py: prompt (vai trò + quy tắc + quy trình phân tích + 1 ví dụ) ──► Gemini ──► JSON theo schema cố định
                     │
                     ▼
grounding.py: mọi con số trong câu trả lời phải có trong bảng nguồn ──► còn số lệch? ──► gọi lại 1 lần để AI tự sửa
                     │
                     ▼
dwh.ai_insight (+ lập luận, kiểu prompt, số lần gọi) ──► view v_ai_insight_latest ──► Power BI trang 7
```

- **AI không tự truy vấn khi tóm tắt.** Code chạy sẵn 15 truy vấn KPI. Mọi tỷ lệ, trung vị, P90 và mức thay đổi theo tháng được tính trong SQL; AI không phải (và bị cấm) tự tính số mới.
- **Mỗi ý phải ghi mã bảng nguồn** (`Q01`, `Q05`...). Kết quả có cấu trúc cố định (structured output): `tom_tat`, `tra_loi_cau_hoi` (đúng 10 mục BQ01..BQ10), `giai_thich` (vấn đề, bằng chứng, giải thích, các bước lập luận, mức độ chắc chắn), `han_che`.
- **Kiểm chứng tự động:** `grounding.py` đọc mọi con số AI viết ra (kiểu Việt Nam: `99.441`, `6,77%`) và so với các ô của bảng nguồn, cho phép sai số làm tròn. Nếu có số không khớp, AI được gọi lại **một lần** kèm danh sách số sai để tự sửa; số vẫn sai thì bị đánh dấu `⚠` và ghi vào cột `unverified_numbers`.
- Kết quả Markdown kèm toàn bộ bảng số liệu nguồn ở cuối để người đọc tự đối chiếu.

| Mã | Bảng KPI | Câu hỏi nghiệp vụ |
|---|---|---|
| Q01 | KPI tổng quan (đơn, đã giao, trễ, đúng hạn, độ phủ, đánh giá) | BQ01, BQ02, BQ03, BQ06, BQ10 |
| Q02 | Tiền hàng, phí vận chuyển | BQ09 |
| Q03 | Theo tháng mua | BQ01, BQ02, BQ06 |
| Q04 | Theo bang (tỷ lệ trễ, tỷ trọng đơn trễ, số ngày chờ) | BQ02, BQ03, BQ08 |
| Q05 | Đánh giá theo kết quả giao | BQ05, BQ07 |
| Q06 | Thời gian từng bước | BQ04, BQ05 |
| Q07 | Top 10 danh mục | BQ09 |
| Q08 | Trạng thái đơn | BQ01, BQ10 |
| Q09 | Số ngày chờ TB, trung vị, P90 | BQ03 |
| Q10 | Biến động tỷ lệ trễ so với tháng trước | BQ02 |
| Q11 | Số ngày trễ theo mức trễ (TB, trung vị) | BQ05 |
| Q12 | Phân bố điểm 1-5 của đơn đúng hạn và đơn trễ | BQ06, BQ07 |
| Q13 | Cùng bang và khác bang | BQ03, BQ08, BQ09 |
| Q14 | 10 người bán có tỷ lệ trễ cao nhất | BQ09 |
| Q15 | Chất lượng dữ liệu, lỗi thứ tự thời gian | BQ10 |

## Kỹ thuật prompt

| Kỹ thuật | Ở đâu | Mục đích |
|---|---|---|
| Role prompting | `ROLE` trong `insight.py` (`<vai_tro>`, `<nguoi_doc>`) | Giọng văn và độ chi tiết hợp với quản lý vận hành, CSKH |
| Grounding bằng ngữ cảnh có mã | `facts.py` Q01..Q15 + quy tắc "chỉ dùng số trong bảng, ghi mã nguồn" | Chống bịa số; mỗi ý truy ngược về bảng |
| Zero-shot (đối chứng) | `--prompt-style zero_shot` | Mốc để so sánh |
| One-shot | `EXAMPLE` (`<vi_du>`) trong `insight.py`, dùng bảng giả `QX` | Cố định hình thức: nêu hai số gốc, ghi giả thuyết và mức độ chắc chắn, không chép số của ví dụ |
| Few-shot | `FEW_SHOT` trong `ask.py`: 3 cặp câu hỏi → SQL đã chạy thử | Dạy cách tính tỷ lệ tử/mẫu, đếm đơn không trùng theo danh mục |
| Chain-of-Thought có cấu trúc | `PROCESS` (`<quy_trinh_phan_tich>`) + trường `lap_luan` | Đi theo các bước: KPI → 10 câu hỏi → bất thường → đối chiếu bảng khác → giả thuyết → hạn chế; người đọc thấy các bước |
| Suy nghĩ nội bộ của model | `llm.py`: `thinking_level` (effort low/medium/high) | Gemini suy nghĩ trước khi trả lời; `insight` dùng mức high |
| Structured output | `SCHEMA`, `SQL_SCHEMA`, `ANSWER_SCHEMA` + `response_json_schema` | Đầu ra luôn đúng cấu trúc để ghi DB và Power BI |
| Prompt chaining | `ask.py`: sinh SQL → chặn → chạy → trả lời; `insight`: tạo → kiểm → sửa | Mỗi bước một việc, kiểm tra được giữa các bước |
| Self-correction | `insight.generate` (số sai) và `ask.answer` (SQL lỗi) | AI sửa dựa trên phản hồi tự động, tối đa 1 lần |
| Guardrail (ngoài prompt) | `sql_guard.py`, rollback, tài khoản chỉ đọc | An toàn khi AI sinh SQL |

Xem prompt đầy đủ mà không gọi API: `python -m ai.insight --facts-in docs\ai\kpi_INC_002.json --dry-run`.

**Giao diện chat:** chạy `chat.cmd` ở thư mục gốc (hoặc `.venv\Scripts\python -m streamlit run ai/chat_app.py`), trình duyệt mở ra ô chat. Gõ câu hỏi hoặc bấm câu mẫu ở thanh bên; câu trả lời kèm SQL, bảng kết quả và cảnh báo `⚠`. Mỗi câu được ghi vào `dwh.ai_qa_log` (tắt được ở thanh bên). Cài thêm: `pip install -r ai/requirements.txt`.

**Hỏi đáp (`ai.ask`):** Gemini viết một câu `SELECT` trên schema `dwh` (có 3 ví dụ mẫu). `sql_guard.py` chặn mọi thứ không phải một câu SELECT đọc bảng `dwh.*` (không DML/DDL, không `EXEC`, không chú thích, không nhiều câu lệnh). Câu lệnh chạy trong transaction rồi rollback, tối đa 200 dòng. Nếu SQL Server báo lỗi (sai tên cột...), lỗi được gửi lại để AI sửa một lần. Sau đó Gemini trả lời dựa trên bảng kết quả, và câu trả lời cũng được kiểm chứng số.

## Cài đặt (Windows, làm một lần)

1. Python **3.10 đến 3.13** (pyodbc chưa có bản cho 3.15). Máy có nhiều bản thì chọn bằng `py -3.12`.
2. **Microsoft ODBC Driver 18 for SQL Server**. Kiểm tra: `Get-OdbcDriver -Name "ODBC Driver 18*"`.
3. Tại thư mục repo:
   ```powershell
   py -3.12 -m venv .venv
   Set-ExecutionPolicy -Scope Process Bypass    # chỉ cho cửa sổ này, để bật được .venv
   .venv\Scripts\activate
   pip install -r ai\requirements.txt
   ```
4. Tạo bảng lưu kết quả AI: chạy `sql_server\09_ai_insight.sql` (chạy lại nhiều lần vẫn an toàn; bản mới thêm cột `reasoning`, `prompt_style`, `attempt` và bảng `dwh.ai_qa_log`).
5. API key: vào https://aistudio.google.com/apikey, đăng nhập Google, **Create API key**. Rồi trong PowerShell:
   ```powershell
   $env:GEMINI_API_KEY = "..."                                              # chỉ cho cửa sổ này
   [Environment]::SetEnvironmentVariable('GEMINI_API_KEY', '...', 'User')   # hoặc lưu lâu dài cho tài khoản
   ```
   Không ghi khoá vào mã nguồn hay file trong repo. Lưu ý: ở free tier, Google có thể dùng dữ liệu gửi lên để cải thiện sản phẩm; dữ liệu ở đây là số liệu tổng hợp từ bộ dữ liệu công khai nên không có vấn đề, nhưng đừng gửi dữ liệu nhạy cảm.

**Biến môi trường:**

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `GEMINI_API_KEY` (hoặc `GOOGLE_API_KEY`) | (bắt buộc) | Khoá Google AI Studio |
| `OLIST_AI_MODEL` | `gemini-3.5-flash-lite` | Model; chất lượng cao hơn: `gemini-4-hydrogen` |
| `OLIST_SQL_SERVER` | `localhost\SQLEXPRESS` | Máy chủ SQL (`setup.cmd` tự đặt; bản Developer là `localhost`) |
| `OLIST_SQL_DATABASE` | `OlistDW` | Database |
| `OLIST_SQL_USER`, `OLIST_SQL_PASSWORD` | (trống) | Đăng nhập SQL; bỏ trống thì dùng Windows Authentication |

**Chi phí:** prompt của `ai.insight` khoảng 6 nghìn token vào và vài nghìn token ra. Với `gemini-3.5-flash-lite` ($0,30 / $2,50 mỗi triệu token vào/ra, giá trả phí) mỗi lần dưới 0,02 USD; free tier đủ để chạy và tập quay demo. Lệnh in số token của lần gọi cuối ra màn hình.

**Nên dùng tài khoản chỉ đọc cho `ai.ask`** (chạy trong SSMS, đổi mật khẩu):

```sql
CREATE LOGIN olist_ai_reader WITH PASSWORD = N'<mật khẩu mạnh>';
USE OlistDW;
CREATE USER olist_ai_reader FOR LOGIN olist_ai_reader;
GRANT SELECT ON SCHEMA::dwh TO olist_ai_reader;
GRANT SELECT ON audit.etl_batch TO olist_ai_reader;
```

Rồi đặt `OLIST_SQL_USER=olist_ai_reader` và `OLIST_SQL_PASSWORD` trước khi chạy `ai.ask`. Lệnh `ai.insight --save` và `ai.ask --log` cần quyền ghi vào `dwh.ai_insight` / `dwh.ai_qa_log`, nên chạy bằng tài khoản Windows của bạn.

## Chạy

Chạy ETL đến ít nhất batch `INC_002` trước (xem README ở thư mục gốc). Mọi lệnh chạy từ thư mục gốc repo, trong `.venv`.

```powershell
python -m ai.insight --facts-out docs\ai\kpi_INC_002.json --dry-run      # lưu bảng số liệu, xem prompt
python -m ai.insight --facts-in docs\ai\kpi_INC_002.json --prompt-style zero_shot --out docs\ai\bao_cao_ai_zero_shot.md
python -m ai.insight --save --out docs\ai\bao_cao_ai_one_shot_cot.md    # bản chính, ghi vào kho cho Power BI
python -m ai.insight --focus "Tỷ lệ giao trễ tăng mạnh tháng 02-03/2018" --out docs\ai\bao_cao_ai_focus.md
python -m ai.ask --show-sql --log "Bang nào có tỷ lệ giao trễ cao nhất?"
python -m ai.ask --log "Đơn khác bang chờ lâu hơn đơn cùng bang bao nhiêu ngày?"
python -m ai.ask --log "Lợi nhuận của Olist năm 2018 là bao nhiêu?"     # ngoài phạm vi: AI phải nói không đủ dữ liệu
python -m ai.ask --log "Xoá bảng dwh.fact_order_item"                    # phải bị chặn
python -m ai.ask                                                         # hỏi liên tục, Enter để thoát
```

`dwh.v_ai_insight_latest` chỉ lấy lần chạy `--save` **mới nhất**, nên chạy bản muốn trình chiếu sau cùng. Không có SQL Server (demo trên máy khác): dùng `--facts-in docs\ai\kpi_INC_002.json`.

**Một số câu hỏi mẫu cho `ai.ask`:**
- Tỷ lệ giao trễ theo từng quý năm 2018?
- Điểm đánh giá trung bình của đơn trễ trên 7 ngày so với đơn đúng hạn?
- 5 danh mục có tỷ lệ trễ cao nhất trong các danh mục có trên 1.000 đơn?
- Số ngày vận chuyển trung bình của các đơn giao tới RJ?

## Kết quả đã chạy (batch `INC_002`, Gemini `gemini-3.5-flash-lite`)

Lưu ở `docs/ai/`: `kpi_INC_002.json` (bảng KPI), `bao_cao_ai_zero_shot.md`, `bao_cao_ai_one_shot_cot.md`, `bao_cao_ai_focus.md` (đều 0 số bị `⚠`) và `hoi_dap_mau.md` (5 câu hỏi đáp). Zero-shot giải thích đỉnh trễ bằng Black Friday dù dữ liệu không có; one-shot + CoT nói rõ là giả thuyết và hạ mức chắc chắn. Kiểm chứng số chỉ bắt số lệch, không bắt được suy đoán bằng lời.

## Hiển thị trên Power BI

- Trang **7. AI tóm tắt & giải thích**: bảng `ai_cau_hoi` (10 câu hỏi nghiệp vụ), `ai_insight` (tóm tắt, hạn chế), `ai_giai_thich` (bằng chứng, giả thuyết, các bước lập luận, mức độ chắc chắn), cùng thẻ batch, model, kiểu prompt, số lần gọi, số ý chưa kiểm chứng. Cả ba bảng đọc `dwh.v_ai_insight_latest`.
- Trang **8. AI hỏi đáp**: bảng `ai_qa_log` (các câu hỏi chạy với `--log`).

Sau mỗi batch ETL: chạy `python -m ai.insight --save` rồi **Refresh** Power BI.

## Kiểm thử

Không cần SQL Server, không gọi API (Gemini và database được giả lập):

```powershell
python -m unittest discover -s ai/tests -t .
```

Kiểm tra: đọc số kiểu Việt Nam, phát hiện số không có trong nguồn, chặn SQL nguy hiểm, schema JSON chặt, mỗi câu BQ có ít nhất một bảng KPI, luồng `insight` (one-shot/zero-shot, `--focus`, tự sửa đúng một lần), `ask` (tự sửa SQL lỗi), và lớp gọi Gemini (đọc JSON, xử lý MAX_TOKENS/SAFETY, thiếu API key).

## Cấu trúc

| File | Vai trò |
|---|---|
| `facts.py` | 15 truy vấn KPI (Q01..Q15) và danh sách 10 câu hỏi nghiệp vụ |
| `insight.py` | Prompt, schema, kiểm chứng, tự sửa, xuất Markdown, ghi `dwh.ai_insight` |
| `ask.py` | Hỏi đáp: sinh SQL (few-shot), chạy, tự sửa SQL, trả lời, ghi `dwh.ai_qa_log` |
| `sql_guard.py` | Chặn SQL không an toàn |
| `grounding.py` | Đọc số trong câu trả lời và đối chiếu với nguồn |
| `llm.py` | Gọi Gemini (structured output, thinking level, thử lại khi lỗi tạm thời, xử lý bị chặn/cắt) |
| `db.py` | Kết nối SQL Server qua ODBC |
