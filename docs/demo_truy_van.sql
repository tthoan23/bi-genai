/* Truy vấn dán sẵn cho video demo (SSMS, database OlistDW). Chạy từng khối bằng cách bôi đen rồi F5.
   Chỉ đọc dữ liệu, không thay đổi gì. Trạng thái kho mong đợi: đã nạp INC_002. */
USE OlistDW;
GO

/* ===== PHẦN 2. KHO DỮ LIỆU ===== */

-- 2.1 Bốn schema và số bảng
SELECT s.name AS schema_name, COUNT(*) AS so_bang
FROM sys.tables t JOIN sys.schemas s ON s.schema_id = t.schema_id
WHERE s.name IN ('staging','intermediate','dwh','audit')
GROUP BY s.name ORDER BY s.name;

-- 2.2 Hai bảng fact (grain khác nhau)
SELECT 'fact_order_experience (1 đơn = 1 dòng)' AS bang, COUNT(*) AS so_dong FROM dwh.fact_order_experience
UNION ALL
SELECT 'fact_order_item (1 dòng hàng = 1 dòng)', COUNT(*) FROM dwh.fact_order_item;

-- 2.3 Vì sao tách hai fact: nối nhầm thì điểm đánh giá bị nhân theo số dòng hàng (đơn đã giao: 4,16 so với 4,08)
SELECT 'Đúng: tính trên bảng 1 đơn = 1 dòng' AS cach_tinh,
       CAST(AVG(1.0 * representative_review_score) AS decimal(18,2)) AS diem_tb
FROM dwh.fact_order_experience WHERE delivered_count = 1
UNION ALL
SELECT 'Sai: nối sang bảng dòng hàng rồi lấy trung bình',
       CAST(AVG(1.0 * e.representative_review_score) AS decimal(18,2))
FROM dwh.fact_order_item i JOIN dwh.fact_order_experience e ON e.order_id = i.order_id
WHERE e.delivered_count = 1;

-- 2.4 Khóa đặc biệt của dim_date (0, -1, -2)
SELECT date_key, member_type FROM dwh.dim_date WHERE date_key <= 0 ORDER BY date_key;


/* ===== PHẦN 4. CHỨNG MINH ETL (đọc kết quả đã có) ===== */

-- 4.1 Ba đợt nạp
SELECT batch_id, batch_seq, batch_type, status, started_at, ended_at
FROM audit.etl_batch ORDER BY batch_seq;

-- 4.2 Các lần chạy (cột attempt = số lần thử)
SELECT run_id, batch_id, attempt, status, error_message FROM audit.etl_run ORDER BY run_id;

-- 4.3 Mốc LSET / CET của từng bảng nguồn
SELECT source_name, lset, cet, current_batch_id, last_batch_id FROM audit.etl_metadata;

-- 4.4 Nhật ký từng bước của lần chạy gần nhất (số dòng đọc, nạp, loại)
SELECT step, table_name, rows_read, rows_loaded, rows_rejected, status
FROM audit.etl_step_log
WHERE run_id = (SELECT MAX(run_id) FROM audit.etl_run) AND step <> 'test'
ORDER BY log_id;

-- 4.5 Mười chín kiểm thử (T13 là cảnh báo có chủ đích)
SELECT table_name AS ma_test, status, rows_rejected AS so_dong_bat_thuong, error_message
FROM audit.etl_step_log
WHERE run_id = (SELECT MAX(run_id) FROM audit.etl_run) AND step = 'test'
ORDER BY table_name;

-- 4.6 Bảng chứa dòng bị loại (rỗng khi chưa chạy INC_003)
SELECT COUNT(*) AS so_dong_bi_loai FROM audit.reject_row;


/* ===== PHẦN 5. ĐỐI CHIẾU SỐ TRÊN POWER BI ===== */

-- 5.1 Số trên các thẻ trang 1: 99.441 đơn, 96.478 đã giao, 6,77%, 12,56 ngày, 4,09, 99,23%
SELECT SUM(order_count) AS so_don,
       SUM(delivered_count) AS so_don_da_giao,
       CAST(100.0 * SUM(late_count) / NULLIF(SUM(delivery_eligible_count), 0) AS decimal(18,2)) AS ty_le_tre_pct,
       CAST(AVG(delivery_seconds / 86400.0) AS decimal(18,2)) AS so_ngay_cho_tb,
       CAST(AVG(1.0 * representative_review_score) AS decimal(18,2)) AS diem_tb,
       CAST(100.0 * SUM(reviewed_order_count) / SUM(order_count) AS decimal(18,2)) AS ty_le_co_danh_gia_pct
FROM dwh.fact_order_experience;

-- 5.2 Bẫy cách so sánh: so theo giờ (8,11%) hay theo ngày (6,77%). Ngày dự kiến không có giờ nên nhóm so theo ngày
SELECT CAST(100.0 * SUM(CASE WHEN delivered_ts > estimated_ts THEN 1 ELSE 0 END) / SUM(delivery_eligible_count) AS decimal(18,2)) AS theo_gio_pct,
       CAST(100.0 * SUM(late_count) / SUM(delivery_eligible_count) AS decimal(18,2)) AS theo_ngay_pct
FROM dwh.fact_order_experience WHERE delivery_eligible_count = 1;

-- 5.3 Bẫy trung bình của tỷ lệ: gộp hai tháng 10/2016 (265 đơn) và 03/2018 (7.003 đơn)
WITH t AS (
  SELECT d.year_month, SUM(f.delivery_eligible_count) AS du, SUM(f.late_count) AS tre
  FROM dwh.fact_order_experience f JOIN dwh.dim_date d ON d.date_key = f.purchase_date_key
  WHERE d.year_month IN ('2016-10', '2018-03') GROUP BY d.year_month)
SELECT year_month, du, tre, CAST(100.0 * tre / du AS decimal(18,2)) AS ty_le_pct FROM t
UNION ALL
SELECT 'Sai: trung bình hai tỷ lệ', NULL, NULL, CAST(AVG(100.0 * tre / du) AS decimal(18,2)) FROM t
UNION ALL
SELECT 'Đúng: tử chia mẫu', SUM(du), SUM(tre), CAST(100.0 * SUM(tre) / SUM(du) AS decimal(18,2)) FROM t;

-- 5.4 Trang 2: bốn bang có số đơn trễ nhiều nhất (SP, RJ, MG, BA)
SELECT TOP (4) g.state_code, SUM(f.late_count) AS so_don_tre,
       CAST(100.0 * SUM(f.late_count) / NULLIF(SUM(f.delivery_eligible_count), 0) AS decimal(18,2)) AS ty_le_tre_pct
FROM dwh.fact_order_experience f JOIN dwh.dim_geography g ON g.geography_key = f.customer_geography_key
GROUP BY g.state_code ORDER BY so_don_tre DESC;

-- 5.5 Trang 3: điểm đánh giá theo kết quả giao (đúng hạn ~4,29; trễ trên 7 ngày ~1,70)
SELECT o.outcome_label, SUM(f.reviewed_order_count) AS so_don_co_danh_gia,
       CAST(AVG(1.0 * f.representative_review_score) AS decimal(18,2)) AS diem_tb
FROM dwh.fact_order_experience f JOIN dwh.dim_delivery_outcome o ON o.outcome_key = f.outcome_key
GROUP BY o.outcome_label, o.sort_order ORDER BY o.sort_order;
