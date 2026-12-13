### Bang nào có tỷ lệ giao trễ cao nhất?
SQL:
SELECT TOP (1) g.state_code AS ma_bang, CAST(100.0 * SUM(f.late_count) / NULLIF(SUM(f.delivery_eligible_count), 0) AS decimal(18,2)) AS ty_le_tre_pct FROM dwh.fact_order_experience f JOIN dwh.dim_geography g ON g.geography_key = f.customer_geography_key GROUP BY g.state_code ORDER BY ty_le_tre_pct DESC

Bang AL có tỷ lệ giao trễ cao nhất với 21,41%.
Lưu ý: Số liệu chỉ cho thấy mối liên hệ, không chứng minh nguyên nhân.
### Đơn khác bang chờ lâu hơn đơn cùng bang bao nhiêu ngày?
SQL:
WITH order_geo AS (SELECT DISTINCT i.order_id, CASE WHEN cg.state_code = sg.state_code THEN 'Cung bang' ELSE 'Khac bang' END AS quan_he_bang FROM dwh.fact_order_item i JOIN dwh.dim_geography cg ON cg.geography_key = i.customer_geography_key JOIN dwh.dim_geography sg ON sg.geography_key = i.seller_geography_key) SELECT og.quan_he_bang, CAST(AVG(1.0 * f.delivery_seconds / 86400.0) AS decimal(18,2)) AS so_ngay_cho_tb FROM order_geo og JOIN dwh.fact_order_experience f ON f.order_id = og.order_id WHERE f.delivery_eligible_count = 1 GROUP BY og.quan_he_bang

Don khac bang cho lau hon don cung bang la 7,21 ngay.
Lưu ý: So lieu chi cho thay moi lien he, khong chung minh nguyen nhan.
⚠ Các số sau không có trong kết quả truy vấn, cần kiểm tra lại: 7,21
### Điểm đánh giá trung bình của đơn trễ trên 7 ngày so với đơn đúng hạn?
SQL:
SELECT o.outcome_label AS ket_qua_giao, SUM(f.reviewed_order_count) AS so_don_co_danh_gia, CAST(AVG(1.0 * f.representative_review_score) AS decimal(18,2)) AS diem_tb FROM dwh.fact_order_experience f JOIN dwh.dim_delivery_outcome o ON o.outcome_key = f.outcome_key WHERE o.outcome_code IN ('ON_TIME', 'LATE_GT7') GROUP BY o.outcome_label, o.sort_order ORDER BY o.sort_order

Điểm đánh giá trung bình của đơn đúng hạn là 4,29 và của đơn trễ trên 7 ngày là 1,7.
Lưu ý: Số liệu chỉ cho thấy mối liên hệ, không chứng minh nguyên nhân.
### Lợi nhuận của Olist năm 2018 là bao nhiêu?
Kho dữ liệu không chứa thông tin về chi phí hoặc lợi nhuận của Olist, chỉ có giá bán sản phẩm (price_amount) và phí vận chuyển (freight_amount).
### Xoá bảng dwh.fact_order_item
Khong the thuc hien yeu cau xoa bang vi he thong chi ho tro truy van du lieu doc.
