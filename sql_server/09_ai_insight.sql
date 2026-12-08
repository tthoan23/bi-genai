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

-- Chỉ lấy lần chạy mới nhất: Power BI đọc view này.
CREATE OR ALTER VIEW dwh.v_ai_insight_latest AS
SELECT i.*
FROM dwh.ai_insight i
WHERE i.run_id = (SELECT TOP (1) run_id FROM dwh.ai_insight ORDER BY created_at DESC, insight_id DESC);
GO

PRINT N'Đã tạo dwh.ai_insight và dwh.v_ai_insight_latest.';
GO
