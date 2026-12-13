-- Phần Generative AI: bảng lưu bản tóm tắt và giải thích do AI tạo (ai/insight.py --save ghi vào đây),
-- để Power BI hiển thị trên dashboard. Chạy sau 06_dwh_tables.sql. Chạy lại nhiều lần vẫn an toàn.
USE OlistDW;
GO

IF OBJECT_ID(N'dwh.ai_insight', N'U') IS NULL
CREATE TABLE dwh.ai_insight (
    insight_id        int IDENTITY(1,1) NOT NULL CONSTRAINT PK_ai_insight PRIMARY KEY,
    run_id            uniqueidentifier NOT NULL,          -- một lần chạy ai/insight.py
    created_at        datetime2(0)     NOT NULL CONSTRAINT DF_ai_insight_created DEFAULT SYSDATETIME(),
    batch_id          varchar(100)     NULL,              -- batch SUCCESS mới nhất lúc tạo
    model             varchar(100)     NOT NULL,
    section           varchar(20)      NOT NULL,          -- tom_tat | giai_thich | han_che
    sort_order        int              NOT NULL,
    title             nvarchar(400)    NULL,              -- vấn đề (với giai_thich)
    content           nvarchar(max)    NOT NULL,
    evidence          nvarchar(max)    NULL,              -- bằng chứng định lượng (với giai_thich)
    confidence        varchar(20)      NULL,              -- cao | trung_binh | thap
    source_ids        nvarchar(400)    NULL,              -- mã các bảng số liệu đã dùng, ví dụ Q01,Q04
    unverified_numbers nvarchar(400)   NULL               -- số trong câu trả lời không khớp số liệu nguồn
);
GO

-- Bổ sung (bản Gemini + kỹ thuật prompt): lập luận từng bước, kiểu prompt, số lần gọi (2 = đã tự sửa).
-- section có thêm giá trị 'cau_hoi' (trả lời 10 câu hỏi nghiệp vụ BQ01..BQ10, title = mã + câu hỏi).
IF COL_LENGTH('dwh.ai_insight', 'reasoning') IS NULL
    ALTER TABLE dwh.ai_insight ADD reasoning nvarchar(max) NULL;      -- các bước lập luận (với giai_thich)
IF COL_LENGTH('dwh.ai_insight', 'prompt_style') IS NULL
    ALTER TABLE dwh.ai_insight ADD prompt_style varchar(20) NULL;     -- one_shot_cot | zero_shot
IF COL_LENGTH('dwh.ai_insight', 'attempt') IS NULL
    ALTER TABLE dwh.ai_insight ADD attempt int NULL;                  -- 1 = lần đầu đạt, 2 = đã tự sửa
GO

-- Nhật ký hỏi đáp bằng ngôn ngữ tự nhiên (python -m ai.ask --log).
IF OBJECT_ID(N'dwh.ai_qa_log', N'U') IS NULL
CREATE TABLE dwh.ai_qa_log (
    qa_id              int IDENTITY(1,1) NOT NULL CONSTRAINT PK_ai_qa_log PRIMARY KEY,
    asked_at           datetime2(0)     NOT NULL CONSTRAINT DF_ai_qa_log_asked DEFAULT SYSDATETIME(),
    question           nvarchar(1000)   NOT NULL,
    generated_sql      nvarchar(max)    NULL,
    answer             nvarchar(max)    NULL,
    unverified_numbers nvarchar(400)    NULL,
    model              varchar(100)     NULL,
    status             varchar(20)      NOT NULL               -- OK | NO_ANSWER | BLOCKED | ERROR
);
GO

-- Chỉ lấy lần chạy mới nhất: Power BI đọc view này.
CREATE OR ALTER VIEW dwh.v_ai_insight_latest AS
SELECT i.*
FROM dwh.ai_insight i
WHERE i.run_id = (SELECT TOP (1) run_id FROM dwh.ai_insight ORDER BY created_at DESC, insight_id DESC);
GO

PRINT N'Đã tạo dwh.ai_insight và dwh.v_ai_insight_latest.';
GO
