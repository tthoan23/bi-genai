"""Các bảng số liệu (KPI) lấy từ kho dwh làm căn cứ cho AI.

Mỗi bảng có mã (Q01, Q02...). AI chỉ được dùng số trong các bảng này và phải ghi mã bảng làm nguồn,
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
                       "so_ngay_cho_tb = số ngày từ lúc mua đến lúc nhận, trung bình trên đơn đủ điều kiện.",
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
                                       AS so_ngay_cho_tb
FROM dwh.fact_order_experience""",
    },
    {
        "id": "Q02",
        "title": "Giá trị hàng bán",
        "description": "Tổng tiền hàng và phí vận chuyển (BRL) trên mọi dòng sản phẩm.",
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
        "description": "Chỉ các bang có từ 100 đơn đủ điều kiện xét giao trở lên, xếp theo tỷ lệ trễ giảm dần.",
        "sql": """
SELECT g.state_code                     AS bang,
       SUM(f.order_count)               AS so_don,
       SUM(f.delivery_eligible_count)   AS du_dieu_kien,
       SUM(f.late_count)                AS so_don_tre,
       CAST(100.0 * SUM(f.late_count) / NULLIF(SUM(f.delivery_eligible_count), 0) AS decimal(6,2)) AS ty_le_tre_pct,
       CAST(AVG(CASE WHEN f.delivery_eligible_count = 1 THEN f.delivery_seconds / 86400.0 END) AS decimal(6,2))
                                        AS so_ngay_cho_tb,
       CAST(AVG(1.0 * f.representative_review_score) AS decimal(4,2)) AS diem_tb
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
        "sql": """
SELECT s.status_label  AS trang_thai,
       s.status_group  AS nhom,
       SUM(f.order_count) AS so_don
FROM dwh.fact_order_experience f
JOIN dwh.dim_order_status s ON s.status_key = f.status_key
GROUP BY s.status_label, s.status_group
ORDER BY so_don DESC""",
    },
]


def collect(conn) -> dict:
    """Chạy mọi truy vấn, trả về {"batch_id": ..., "tables": [...]}."""
    tables = []
    for q in QUERIES:
        result = db.query(conn, q["sql"])
        tables.append({"id": q["id"], "title": q["title"], "description": q["description"],
                       "columns": result["columns"], "rows": result["rows"]})
    return {"batch_id": db.latest_success_batch(conn), "tables": tables}


def save(facts: dict, path: str) -> None:
    pathlib.Path(path).write_text(json.dumps(facts, ensure_ascii=False, indent=1), encoding="utf-8")


def load(path: str) -> dict:
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
