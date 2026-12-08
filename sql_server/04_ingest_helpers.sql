-- Thủ tục hỗ trợ Ingest_Staging.dtsx. Chạy sau 01_audit.sql, trước 08_ingest_ssis.sql
-- (08 gọi audit.usp_mark_ingested). Chạy lại nhiều lần vẫn an toàn.
USE OlistDW;
GO

-- Dọn các thủ tục của cách nạp cũ (Task 2), không còn package nào gọi.
DROP PROCEDURE IF EXISTS audit.usp_swap_staging;
DROP PROCEDURE IF EXISTS audit.usp_write_ingest_audit;
DROP PROCEDURE IF EXISTS audit.usp_mark_failed;
GO

-- -----------------------------------------------------------------------------
-- Đánh dấu đã nạp xong staging. Master.dtsx chuyển sang SUCCESS sau khi các bước
-- Transform, Load và Test chạy xong, nên ở đây chỉ dừng ở INGESTED.
-- -----------------------------------------------------------------------------
CREATE OR ALTER PROC audit.usp_mark_ingested
    @run_id   int,
    @batch_id varchar(100)
AS
BEGIN
    SET NOCOUNT ON;
    UPDATE audit.etl_run
       SET status = 'INGESTED'
     WHERE run_id = @run_id;

    UPDATE audit.etl_batch
       SET status = 'INGESTED'
     WHERE batch_id = @batch_id;
END
GO

PRINT N'Đã tạo thủ tục audit.usp_mark_ingested.';
GO
