"""Các bảng số liệu (KPI) lấy từ kho dwh làm căn cứ cho AI.

Mỗi bảng có mã (Q01..Q15) và danh sách câu hỏi nghiệp vụ (BQ01..BQ10) mà bảng đó trả lời. AI chỉ được dùng số trong các bảng này và phải ghi mã bảng làm nguồn,
nên mọi câu AI viết đều đối chiếu ngược lại được (xem grounding.py).
Các tỷ lệ đã tính sẵn bằng tử số / mẫu số (không lấy trung bình của tỷ lệ), đơn vị là %.
"""
from __future__ import annotations

import json
import pathlib

from . import db

QUERIES = [
    {
        "id": "Q01",
        "title": "KPI tổng quan",
        "description": "Toàn bộ đơn hàng trong kho. ty_le_tre_pct = đơn trễ / đơn đủ điều kiện xét giao. "
                       "so_ngay_cho_tb = số ngày từ lúc mua đến lúc nhận, trung bình trên đơn đủ điều kiện. "
                       "do_phu_du_lieu_giao_pct = đơn đủ điều kiện / đơn đã giao. "
                       "ty_le_co_danh_gia_pct = đơn có đánh giá / tổng số đơn.",
        "bq": ["BQ01", "BQ02", "BQ03", "BQ06", "BQ10"],
        "sql": """
SELECT SUM(order_count)                AS so_don,
       SUM(delivered_count)            AS so_don_da_giao,
       SUM(delivery_eligible_count)    AS so_don_du_dieu_kien_xet_giao,
       SUM(late_count)                 AS so_don_tre,
       CAST(100.0 * SUM(late_count) / NULLIF(SUM(delivery_eligible_count), 0) AS decimal(6,2)) AS ty_le_tre_pct,
       CAST(AVG(1.0 * representative_review_score) AS decimal(4,2))                         AS diem_danh_gia_tb,
       CAST(100.0 * SUM(low_review_order_count) / NULLIF(SUM(reviewed_order_count), 0) AS decimal(6,2))
                                       AS ty_le_danh_gia_thap_pct,
       CAST(AVG(CASE WHEN delivery_eligible_count = 1 THEN delivery_seconds / 86400.0 END) AS decimal(6,2))
                                       AS so_ngay_cho_tb,
       CAST(100.0 * SUM(on_time_count) / NULLIF(SUM(delivery_eligible_count), 0) AS decimal(6,2)) AS ty_le_dung_han_pct,
       CAST(100.0 * SUM(delivery_eligible_count) / NULLIF(SUM(delivered_count), 0) AS decimal(6,2))
                                       AS do_phu_du_lieu_giao_pct,
       SUM(reviewed_order_count)       AS so_don_co_danh_gia,
       CAST(100.0 * SUM(reviewed_order_count) / NULLIF(SUM(order_count), 0) AS decimal(6,2)) AS ty_le_co_danh_gia_pct
FROM dwh.fact_order_experience""",
    },
    {
        "id": "Q02",
        "title": "Giá trị hàng bán",
        "description": "Tổng tiền hàng và phí vận chuyển (BRL) trên mọi dòng sản phẩm.",
        "bq": ["BQ09"],
        "sql": """
SELECT CAST(SUM(price_amount) AS decimal(18,2))   AS tien_hang_brl,
       CAST(SUM(freight_amount) AS decimal(18,2)) AS phi_van_chuyen_brl,
       COUNT(*)                                   AS so_dong_hang
FROM dwh.fact_order_item""",
    },
    {
        "id": "Q03",
        "title": "Xu hướng theo tháng mua",
        "description": "Mỗi dòng là một tháng đặt mua (YYYY-MM). Tháng đầu và cuối của bộ dữ liệu có rất ít đơn, "
                       "không nên dùng để kết luận xu hướng.",
        "bq": ["BQ01", "BQ02", "BQ06"],
        "sql": """
SELECT d.year_month                     AS thang,
       SUM(f.order_count)               AS so_don,
       SUM(f.delivery_eligible_count)   AS du_dieu_kien,
       SUM(f.late_count)                AS so_don_tre,
       CAST(100.0 * SUM(f.late_count) / NULLIF(SUM(f.delivery_eligible_count), 0) AS decimal(6,2)) AS ty_le_tre_pct,
       CAST(AVG(1.0 * f.representative_review_score) AS decimal(4,2))                            AS diem_tb
FROM dwh.fact_order_experience f
JOIN dwh.dim_date d ON d.date_key = f.purchase_date_key
WHERE d.member_type = N'Calendar'
GROUP BY d.year_month
ORDER BY d.year_month""",
    },
    {
        "id": "Q04",
        "title": "Theo bang của khách hàng",
        "description": "Chỉ các bang có từ 100 đơn đủ điều kiện xét giao trở lên, xếp theo tỷ lệ trễ giảm dần. "
                       "ty_trong_don_tre_pct = số đơn trễ của bang / tổng số đơn trễ của các bang trong bảng.",
        "bq": ["BQ02", "BQ03", "BQ08"],
        "sql": """
SELECT g.state_code                     AS bang,
       SUM(f.order_count)               AS so_don,
       SUM(f.delivery_eligible_count)   AS du_dieu_kien,
       SUM(f.late_count)                AS so_don_tre,
       CAST(100.0 * SUM(f.late_count) / NULLIF(SUM(f.delivery_eligible_count), 0) AS decimal(6,2)) AS ty_le_tre_pct,
       CAST(AVG(CASE WHEN f.delivery_eligible_count = 1 THEN f.delivery_seconds / 86400.0 END) AS decimal(6,2))
                                        AS so_ngay_cho_tb,
       CAST(AVG(1.0 * f.representative_review_score) AS decimal(4,2)) AS diem_tb,
       CAST(100.0 * SUM(f.late_count) / NULLIF(SUM(SUM(f.late_count)) OVER (), 0) AS decimal(6,2)) AS ty_trong_don_tre_pct
FROM dwh.fact_order_experience f
JOIN dwh.dim_geography g ON g.geography_key = f.customer_geography_key
GROUP BY g.state_code
HAVING SUM(f.delivery_eligible_count) >= 100
ORDER BY ty_le_tre_pct DESC""",
    },
    {
        "id": "Q05",
        "title": "Đánh giá theo kết quả giao hàng",
        "description": "So điểm đánh giá giữa đơn đúng hạn và các nhóm trễ. ty_le_danh_gia_thap_pct = đơn có điểm 1-2 "
                       "/ đơn có đánh giá.",
        "bq": ["BQ05", "BQ07"],
        "sql": """
SELECT o.outcome_code,
       o.outcome_label,
       SUM(f.order_count)            AS so_don,
       SUM(f.reviewed_order_count)   AS so_don_co_danh_gia,
       CAST(AVG(1.0 * f.representative_review_score) AS decimal(4,2)) AS diem_tb,
       CAST(100.0 * SUM(f.low_review_order_count) / NULLIF(SUM(f.reviewed_order_count), 0) AS decimal(6,2))
                                     AS ty_le_danh_gia_thap_pct
FROM dwh.fact_order_experience f
JOIN dwh.dim_delivery_outcome o ON o.outcome_key = f.outcome_key
GROUP BY o.outcome_code, o.outcome_label, o.sort_order
ORDER BY o.sort_order""",
    },
    {
        "id": "Q06",
        "title": "Thời gian từng bước giao hàng (ngày, trung bình)",
        "description": "Trên đơn đủ điều kiện xét giao, bỏ các đơn có mốc thời gian sai thứ tự. "
                       "duyet = mua đến duyệt; chuan_bi = duyệt đến giao cho vận chuyển; van_chuyen = đến tay khách. "
                       "so_ngay_tre_tb chỉ tính trên đơn trễ.",
        "bq": ["BQ04", "BQ05"],
        "sql": """
SELECT CAST(AVG(CASE WHEN invalid_approval_sequence = 0 THEN approval_seconds / 86400.0 END) AS decimal(6,2)) AS duyet_ngay_tb,
       CAST(AVG(CASE WHEN invalid_handling_sequence = 0 THEN handling_seconds / 86400.0 END) AS decimal(6,2)) AS chuan_bi_ngay_tb,
       CAST(AVG(CASE WHEN invalid_transit_sequence = 0 THEN transit_seconds / 86400.0 END) AS decimal(6,2))  AS van_chuyen_ngay_tb,
       CAST(AVG(CASE WHEN late_count = 1 THEN 1.0 * late_days END) AS decimal(6,2))                          AS so_ngay_tre_tb
FROM dwh.fact_order_experience
WHERE delivery_eligible_count = 1""",
    },
    {
        "id": "Q07",
        "title": "Top 10 danh mục theo tiền hàng",
        "description": "so_don = số đơn có ít nhất một sản phẩm thuộc danh mục; tỷ lệ trễ và điểm tính trên các đơn đó "
                       "(một đơn có nhiều danh mục được tính cho mỗi danh mục).",
        "bq": ["BQ09"],
        "sql": """
WITH rev AS (
    SELECT p.category_name_english AS danh_muc, SUM(i.price_amount) AS tien_hang
    FROM dwh.fact_order_item i
    JOIN dwh.dim_product p ON p.product_key = i.product_key
    GROUP BY p.category_name_english
), cat_order AS (
    SELECT DISTINCT p.category_name_english AS danh_muc, i.order_id
    FROM dwh.fact_order_item i
    JOIN dwh.dim_product p ON p.product_key = i.product_key
)
SELECT TOP (10)
       r.danh_muc,
       CAST(r.tien_hang AS decimal(18,2)) AS tien_hang_brl,
       COUNT(*)                           AS so_don,
       CAST(100.0 * SUM(f.late_count) / NULLIF(SUM(f.delivery_eligible_count), 0) AS decimal(6,2)) AS ty_le_tre_pct,
       CAST(AVG(1.0 * f.representative_review_score) AS decimal(4,2))                            AS diem_tb
FROM rev r
JOIN cat_order c ON c.danh_muc = r.danh_muc
JOIN dwh.fact_order_experience f ON f.order_id = c.order_id
GROUP BY r.danh_muc, r.tien_hang
ORDER BY r.tien_hang DESC""",
    },
    {
        "id": "Q08",
        "title": "Phân bố trạng thái đơn",
        "description": "Số đơn theo trạng thái hiện tại.",
        "bq": ["BQ01", "BQ10"],
        "sql": """
SELECT s.status_label  AS trang_thai,
       s.status_group  AS nhom,
       SUM(f.order_count) AS so_don
FROM dwh.fact_order_experience f
JOIN dwh.dim_order_status s ON s.status_key = f.status_key
GROUP BY s.status_label, s.status_group
ORDER BY so_don DESC""",
    },
    {
        "id": "Q09",
        "title": "Thời gian khách chờ (ngày): trung bình, trung vị, P90",
        "description": "Từ lúc mua đến lúc nhận, trên đơn đủ điều kiện xét giao có mốc thời gian đúng thứ tự. "
                       "p90_ngay: 90% số đơn nhận hàng trong số ngày này.",
        "bq": ["BQ03"],
        "sql": """
WITH d AS (
    SELECT delivery_seconds / 86400.0 AS ngay
    FROM dwh.fact_order_experience
    WHERE delivery_eligible_count = 1 AND invalid_delivery_sequence = 0 AND delivery_seconds IS NOT NULL
)
SELECT TOP (1)
       COUNT(*) OVER ()                                                                AS so_don,
       CAST(AVG(ngay) OVER () AS decimal(6,2))                                         AS tb_ngay,
       CAST(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY ngay) OVER () AS decimal(6,2)) AS trung_vi_ngay,
       CAST(PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY ngay) OVER () AS decimal(6,2)) AS p90_ngay
FROM d""",
    },
    {
        "id": "Q10",
        "title": "Biến động tỷ lệ trễ so với tháng trước",
        "description": "Chỉ các tháng mua có từ 500 đơn đủ điều kiện. thay_doi_diem_pct = tỷ lệ trễ tháng này trừ "
                       "tháng trước (điểm phần trăm, đã tính sẵn). Dùng bảng này để nói tháng nào tăng, giảm mạnh.",
        "bq": ["BQ02"],
        "sql": """
WITH m AS (
    SELECT d.year_month, SUM(f.delivery_eligible_count) AS du_dk, SUM(f.late_count) AS tre
    FROM dwh.fact_order_experience f
    JOIN dwh.dim_date d ON d.date_key = f.purchase_date_key
    WHERE d.member_type = N'Calendar'
    GROUP BY d.year_month
), r AS (
    SELECT year_month, du_dk, tre, 100.0 * tre / NULLIF(du_dk, 0) AS tl FROM m WHERE du_dk >= 500
)
SELECT year_month                                             AS thang,
       du_dk                                                  AS du_dieu_kien,
       tre                                                    AS so_don_tre,
       CAST(tl AS decimal(6,2))                               AS ty_le_tre_pct,
       CAST(LAG(tl) OVER (ORDER BY year_month) AS decimal(6,2))      AS ty_le_tre_thang_truoc_pct,
       CAST(tl - LAG(tl) OVER (ORDER BY year_month) AS decimal(6,2)) AS thay_doi_diem_pct
FROM r
ORDER BY year_month""",
    },
    {
        "id": "Q11",
        "title": "Số ngày trễ theo mức trễ",
        "description": "Chỉ đơn trễ. Dòng 'Tất cả đơn trễ' là toàn bộ; các dòng sau theo nhóm 1-3, 4-7, trên 7 ngày.",
        "bq": ["BQ05"],
        "sql": """
WITH t AS (
    SELECT o.outcome_label, o.sort_order, 1.0 * f.late_days AS x
    FROM dwh.fact_order_experience f
    JOIN dwh.dim_delivery_outcome o ON o.outcome_key = f.outcome_key
    WHERE f.late_count = 1
)
SELECT DISTINCT N'Tất cả đơn trễ' AS muc_tre, 0 AS thu_tu,
       COUNT(*) OVER ()                                                             AS so_don_tre,
       CAST(AVG(x) OVER () AS decimal(6,2))                                         AS so_ngay_tre_tb,
       CAST(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY x) OVER () AS decimal(6,2)) AS so_ngay_tre_trung_vi
FROM t
UNION ALL
SELECT DISTINCT outcome_label, sort_order,
       COUNT(*) OVER (PARTITION BY outcome_label),
       CAST(AVG(x) OVER (PARTITION BY outcome_label) AS decimal(6,2)),
       CAST(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY x) OVER (PARTITION BY outcome_label) AS decimal(6,2))
FROM t
ORDER BY thu_tu""",
    },
    {
        "id": "Q12",
        "title": "Phân bố điểm đánh giá: đơn đúng hạn và đơn trễ",
        "description": "Trên đơn đủ điều kiện xét giao có đánh giá. ty_trong_trong_nhom_pct = số đơn của mức điểm "
                       "/ tổng số đơn có đánh giá của nhóm đó.",
        "bq": ["BQ06", "BQ07"],
        "sql": """
WITH s AS (
    SELECT CASE WHEN late_count = 1 THEN N'Trễ' ELSE N'Đúng hạn' END AS nhom,
           representative_review_score AS diem
    FROM dwh.fact_order_experience
    WHERE delivery_eligible_count = 1 AND representative_review_score BETWEEN 1 AND 5
), c AS (
    SELECT nhom, diem, COUNT(*) AS so_don FROM s GROUP BY nhom, diem
)
SELECT nhom, diem, so_don,
       CAST(100.0 * so_don / SUM(so_don) OVER (PARTITION BY nhom) AS decimal(6,2)) AS ty_trong_trong_nhom_pct
FROM c
ORDER BY nhom, diem""",
    },
    {
        "id": "Q13",
        "title": "Đơn giao cùng bang và khác bang (khách và người bán)",
        "description": "Đơn là 'Khác bang' nếu có ít nhất một người bán ở bang khác bang của khách. "
                       "Chỉ đơn có dòng hàng và biết bang của cả hai bên.",
        "bq": ["BQ03", "BQ08", "BQ09"],
        "sql": """
WITH o AS (
    SELECT i.order_id, MAX(CASE WHEN gc.state_code <> gs.state_code THEN 1 ELSE 0 END) AS khac_bang
    FROM dwh.fact_order_item i
    JOIN dwh.dim_geography gc ON gc.geography_key = i.customer_geography_key
    JOIN dwh.dim_geography gs ON gs.geography_key = i.seller_geography_key
    WHERE i.customer_geography_key <> 0 AND i.seller_geography_key <> 0
    GROUP BY i.order_id
)
SELECT CASE o.khac_bang WHEN 1 THEN N'Khác bang' ELSE N'Cùng bang' END AS tuyen,
       SUM(f.order_count)             AS so_don,
       SUM(f.delivery_eligible_count) AS du_dieu_kien,
       CAST(100.0 * SUM(f.late_count) / NULLIF(SUM(f.delivery_eligible_count), 0) AS decimal(6,2)) AS ty_le_tre_pct,
       CAST(AVG(CASE WHEN f.delivery_eligible_count = 1 THEN f.delivery_seconds / 86400.0 END) AS decimal(6,2))
                                      AS so_ngay_cho_tb,
       CAST(AVG(1.0 * f.representative_review_score) AS decimal(4,2)) AS diem_tb
FROM o
JOIN dwh.fact_order_experience f ON f.order_id = o.order_id
GROUP BY o.khac_bang
ORDER BY o.khac_bang""",
    },
    {
        "id": "Q14",
        "title": "10 người bán có tỷ lệ trễ cao nhất (từ 200 đơn đủ điều kiện)",
        "description": "nguoi_ban là 8 ký tự đầu của seller_id. Tỷ lệ trễ tính trên các đơn có sản phẩm của người bán; "
                       "đơn nhiều người bán được tính cho mỗi người bán, nên không quy trách nhiệm trễ cho riêng ai.",
        "bq": ["BQ09"],
        "sql": """
WITH so AS (
    SELECT seller_key, order_id, MAX(seller_geography_key) AS geo_key
    FROM dwh.fact_order_item
    GROUP BY seller_key, order_id
)
SELECT TOP (10)
       LEFT(s.seller_id, 8)  AS nguoi_ban,
       MAX(g.state_code)     AS bang_nguoi_ban,
       COUNT(*)              AS so_don,
       SUM(f.late_count)     AS so_don_tre,
       CAST(100.0 * SUM(f.late_count) / NULLIF(SUM(f.delivery_eligible_count), 0) AS decimal(6,2)) AS ty_le_tre_pct,
       CAST(AVG(1.0 * f.representative_review_score) AS decimal(4,2)) AS diem_tb
FROM so
JOIN dwh.fact_order_experience f ON f.order_id = so.order_id
JOIN dwh.dim_seller s ON s.seller_key = so.seller_key
JOIN dwh.dim_geography g ON g.geography_key = so.geo_key
GROUP BY s.seller_id
HAVING SUM(f.delivery_eligible_count) >= 200
ORDER BY ty_le_tre_pct DESC""",
    },
    {
        "id": "Q15",
        "title": "Chất lượng dữ liệu: đơn đủ điều kiện và lỗi thứ tự thời gian",
        "description": "Theo nhóm trạng thái. loi_giao_vc_truoc_duyet = giao cho vận chuyển trước khi duyệt; "
                       "loi_nhan_truoc_giao_vc = khách nhận trước khi giao cho vận chuyển. Đơn lỗi vẫn giữ, "
                       "chỉ bước sai thứ tự không được tính thời gian.",
        "bq": ["BQ10"],
        "sql": """
SELECT s.status_group                          AS nhom_trang_thai,
       SUM(f.order_count)                      AS so_don,
       SUM(f.delivered_count)                  AS da_giao,
       SUM(f.delivery_eligible_count)          AS du_dieu_kien,
       SUM(f.invalid_approval_sequence)        AS loi_duyet_truoc_mua,
       SUM(f.invalid_handling_sequence)        AS loi_giao_vc_truoc_duyet,
       SUM(f.invalid_transit_sequence)         AS loi_nhan_truoc_giao_vc,
       SUM(f.invalid_delivery_sequence)        AS loi_nhan_truoc_mua,
       SUM(f.invalid_estimated_date)           AS loi_ngay_du_kien,
       SUM(CASE WHEN f.quality_issue_count > 0 THEN 1 ELSE 0 END) AS don_co_loi
FROM dwh.fact_order_experience f
JOIN dwh.dim_order_status s ON s.status_key = f.status_key
GROUP BY s.status_group
ORDER BY so_don DESC""",
    },
]

# 10 câu hỏi nghiệp vụ của báo cáo (mục 2). AI trả lời từng câu dựa trên các bảng có cùng mã BQ.
BUSINESS_QUESTIONS = {
    "BQ01": "Có bao nhiêu đơn, bao nhiêu đơn đã giao?",
    "BQ02": "Tỷ lệ đơn giao trễ là bao nhiêu?",
    "BQ03": "Khách chờ bao lâu từ lúc mua đến lúc nhận hàng?",
    "BQ04": "Bước nào (duyệt, chuẩn bị hàng, vận chuyển) mất nhiều thời gian nhất?",
    "BQ05": "Đơn trễ thì trễ bao nhiêu ngày?",
    "BQ06": "Bao nhiêu đơn có đánh giá, điểm phân bố thế nào?",
    "BQ07": "Đơn trễ và đơn đúng hạn được đánh giá khác nhau thế nào?",
    "BQ08": "Bang nào có nhiều đơn trễ nhất?",
    "BQ09": "Đơn của một danh mục hoặc người bán được giao ra sao?",
    "BQ10": "Bao nhiêu đơn không đủ dữ liệu để tính KPI?",
}


def collect(conn) -> dict:
    """Chạy mọi truy vấn, trả về {"batch_id": ..., "tables": [...]}."""
    tables = []
    for q in QUERIES:
        result = db.query(conn, q["sql"])
        tables.append({"id": q["id"], "title": q["title"], "description": q["description"], "bq": q["bq"],
                       "columns": result["columns"], "rows": result["rows"]})
    return {"batch_id": db.latest_success_batch(conn), "tables": tables}


def save(facts: dict, path: str) -> None:
    pathlib.Path(path).write_text(json.dumps(facts, ensure_ascii=False, indent=1), encoding="utf-8")


def load(path: str) -> dict:
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
