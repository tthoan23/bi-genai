"""Hỏi đáp bằng ngôn ngữ tự nhiên trên kho OlistDW.

Luồng (prompt chaining): câu hỏi -> Gemini viết một câu SELECT trên schema dwh (few-shot) -> kiểm tra an toàn
(sql_guard) -> chạy trên SQL Server (rollback sau khi đọc; nếu SQL lỗi thì gửi lỗi cho AI sửa một lần)
-> Gemini trả lời dựa trên kết quả -> kiểm chứng con số.

Cách dùng (từ thư mục gốc repo):
    python -m ai.ask "Bang nào có tỷ lệ giao trễ cao nhất?"
    python -m ai.ask --show-sql "Điểm đánh giá trung bình của đơn trễ trên 7 ngày là bao nhiêu?"
    python -m ai.ask --log "..."         ghi câu hỏi, SQL và câu trả lời vào dwh.ai_qa_log (Power BI đọc được)
    python -m ai.ask                     không có câu hỏi: vào chế độ hỏi liên tục, gõ trống để thoát
"""
from __future__ import annotations

import argparse
import json
import sys

from . import grounding, llm, sql_guard

MAX_ROWS = 200

SCHEMA_DOC = """Kho dữ liệu SQL Server (T-SQL), schema dwh, galaxy schema:

dwh.fact_order_experience: mỗi dòng một đơn hàng. order_id (khoá), customer_key, customer_geography_key,
  status_key, outcome_key, purchase_date_key, approved_date_key, carrier_date_key, delivered_date_key,
  estimated_date_key, review_answer_date_key (khoá ngày dạng YYYYMMDD; 0 thiếu, -1 chưa xảy ra, -2 lỗi),
  purchase_ts, approved_ts, carrier_ts, delivered_ts, estimated_ts (datetime2),
  order_count (luôn 1), delivered_count, delivery_eligible_count, late_count, on_time_count (0/1),
  approval_seconds, handling_seconds, transit_seconds, delivery_seconds, late_days (int, có thể NULL),
  representative_review_score (1-5, NULL nếu không có đánh giá), reviewed_order_count, low_review_order_count (0/1),
  item_line_count, seller_count, invalid_approval_sequence, invalid_handling_sequence, invalid_transit_sequence,
  invalid_delivery_sequence (0/1, 1 = mốc thời gian sai thứ tự).
dwh.fact_order_item: mỗi dòng một sản phẩm trong đơn. order_id, order_item_id, purchase_date_key,
  shipping_limit_date_key, customer_key, customer_geography_key, product_key, seller_key, seller_geography_key,
  item_line_count, price_amount, freight_amount, item_total_amount (decimal, BRL).
dwh.dim_date: date_key, full_date, day_of_month, day_of_week_number (1 = thứ Hai), day_of_week_name,
  month_number, month_name, year_month ('YYYY-MM'), quarter_number, year_quarter, calendar_year,
  member_type ('Calendar' cho ngày thật; 'Unknown', 'Not yet happened', 'Invalid date' cho khoá 0, -1, -2).
dwh.dim_geography: geography_key, zip_prefix, state_code (mã bang, ví dụ SP, RJ), city_normalized,
  city_state_label, latitude, longitude. Dùng cho cả khách (customer_geography_key) và người bán (seller_geography_key).
dwh.dim_order_status: status_key, order_status, status_label, status_group ('Delivered', 'In progress', 'Not fulfilled').
dwh.dim_delivery_outcome: outcome_key, outcome_code ('ON_TIME', 'LATE_1_3', 'LATE_4_7', 'LATE_GT7', 'NOT_ELIGIBLE'),
  outcome_label, sort_order.
dwh.dim_product: product_key, product_id, category_name_original, category_name_english, product_weight_g, ...
dwh.dim_customer: customer_key, customer_unique_id.   dwh.dim_seller: seller_key, seller_id.
Cột chất lượng trong fact_order_experience: invalid_estimated_date (0/1), quality_issue_count (số lỗi của đơn).
Mỗi dimension có dòng Unknown khoá 0.

Quy tắc tính:
- Tỷ lệ trễ (%) = 100.0 * SUM(late_count) / NULLIF(SUM(delivery_eligible_count), 0). Không lấy trung bình của tỷ lệ.
- Tỷ lệ đánh giá thấp (%) = 100.0 * SUM(low_review_order_count) / NULLIF(SUM(reviewed_order_count), 0).
- Điểm đánh giá trung bình = AVG(1.0 * representative_review_score).
- Số ngày chờ = delivery_seconds / 86400.0, chỉ trên đơn có delivery_eligible_count = 1.
- Phân tích theo danh mục, người bán: lấy đơn từ fact_order_item rồi nối sang fact_order_experience theo order_id,
  dùng DISTINCT để không đếm trùng đơn.
- Cùng bang / khác bang: so dim_geography.state_code của customer_geography_key và seller_geography_key
  trong fact_order_item.
- Làm tròn kết quả bằng CAST(... AS decimal(18,2))."""

# Few-shot: 3 cặp câu hỏi -> SQL mẫu (đã chạy thử trên OlistDW), phủ 3 dạng dễ sai:
# tỷ lệ tử/mẫu theo thời gian, đếm đơn không trùng theo danh mục, so sánh nhóm kết quả giao.
FEW_SHOT = """<vi_du>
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
</vi_du>"""

SQL_SYSTEM = f"""Bạn chuyển câu hỏi tiếng Việt của người dùng thành MỘT câu T-SQL SELECT trên kho dữ liệu dưới đây.
Chỉ đọc các bảng dwh.*, không dùng chú thích, không dùng dấu chấm phẩy. Đặt tên cột kết quả rõ nghĩa
bằng tiếng Việt không dấu. Nếu kết quả có thể nhiều dòng, dùng TOP (50) và ORDER BY phù hợp.
Nếu câu hỏi không trả lời được bằng dữ liệu này, đặt co_the_tra_loi = false và giải thích trong ly_do.

{SCHEMA_DOC}

{FEW_SHOT}"""

SQL_SCHEMA = {
    "type": "object",
    "properties": {
        "co_the_tra_loi": {"type": "boolean"},
        "ly_do": {"type": "string"},
        "sql": {"type": "string"},
    },
    "required": ["co_the_tra_loi", "ly_do", "sql"],
    "additionalProperties": False,
}

ANSWER_SYSTEM = """Bạn trả lời câu hỏi của người dùng CHỈ dựa trên bảng kết quả truy vấn được cung cấp (mã KQ).
- Không tự tính số mới; nêu nguyên các con số trong bảng.
- Viết số theo kiểu Việt Nam: dấu chấm hàng nghìn, dấu phẩy thập phân, giữ số chữ số thập phân như trong bảng.
- Số liệu chỉ cho thấy mối liên hệ, không chứng minh nguyên nhân.
- Nếu bảng rỗng hoặc không đủ để trả lời, nói rõ.
- Viết tiếng Việt, ngắn gọn."""

ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        "tra_loi": {"type": "string"},
        "luu_y": {"type": "string"},
    },
    "required": ["tra_loi", "luu_y"],
    "additionalProperties": False,
}


def _plan_sql(question: str, show_sql: bool, previous: str | None = None, error: str | None = None) -> dict:
    """Bước 1 của chuỗi: sinh SQL. Nếu có previous/error thì đây là lần tự sửa sau khi SQL Server báo lỗi."""
    user = question
    if previous:
        user = (f"{question}\n\nCâu SQL trước đó bị SQL Server báo lỗi:\n{previous}\nLỗi: {error}\n"
                "Hãy viết lại một câu SELECT đúng.")
    plan = llm.call_json(SQL_SYSTEM, user, SQL_SCHEMA, effort="medium")
    if plan["co_the_tra_loi"]:
        plan["sql"] = sql_guard.check(plan["sql"])
        if show_sql:
            print(f"SQL{' (đã sửa)' if previous else ''}:\n{plan['sql']}\n", file=sys.stderr)
    return plan


def answer(question: str, conn, show_sql: bool = False) -> dict:
    """Trả về {"sql", "result", "tra_loi", "luu_y", "kiem_chung"}; ném llm.AIError hoặc sql_guard.UnsafeSQL."""
    from . import db

    plan = _plan_sql(question, show_sql)
    if not plan["co_the_tra_loi"]:
        return {"sql": None, "result": None, "tra_loi": plan["ly_do"], "luu_y": "", "kiem_chung": None}
    sql = plan["sql"]
    try:
        result = db.query(conn, sql, max_rows=MAX_ROWS)
    except db.SqlError as e:  # sai tên cột, sai cú pháp: cho AI sửa một lần
        plan = _plan_sql(question, show_sql, previous=sql, error=str(e)[:500])
        if not plan["co_the_tra_loi"]:
            return {"sql": sql, "result": None, "tra_loi": plan["ly_do"], "luu_y": "", "kiem_chung": None}
        sql = plan["sql"]
        result = db.query(conn, sql, max_rows=MAX_ROWS)

    table = {"id": "KQ", "columns": result["columns"], "rows": result["rows"]}
    payload = (f"Câu hỏi: {question}\n\nCâu SQL đã chạy:\n{sql}\n\nKết quả"
               f"{' (đã cắt còn ' + str(MAX_ROWS) + ' dòng)' if result['truncated'] else ''}:\n"
               + json.dumps(table, ensure_ascii=False))
    reply = llm.call_json(ANSWER_SYSTEM, payload, ANSWER_SCHEMA, effort="low")
    check = grounding.check_item(reply["tra_loi"], ["KQ"], {"KQ": table})
    return {"sql": sql, "result": result, **reply, "kiem_chung": check}


def _print(res: dict) -> None:
    print(res["tra_loi"])
    if res.get("luu_y"):
        print(f"Lưu ý: {res['luu_y']}")
    check = res.get("kiem_chung")
    if check and check["unverified"]:
        print("⚠ Các số sau không có trong kết quả truy vấn, cần kiểm tra lại: " + ", ".join(check["unverified"]))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Hỏi đáp bằng ngôn ngữ tự nhiên trên kho OlistDW")
    ap.add_argument("question", nargs="*", help="câu hỏi; bỏ trống để hỏi liên tục")
    ap.add_argument("--show-sql", action="store_true", help="in câu SQL do AI sinh ra")
    ap.add_argument("--log", action="store_true", help="ghi câu hỏi và câu trả lời vào dwh.ai_qa_log")
    args = ap.parse_args(argv)

    from . import db
    conn = db.connect()
    if args.question:
        return _ask_once(" ".join(args.question), conn, args.show_sql, args.log)
    while True:
        q = input("\nCâu hỏi (Enter để thoát): ").strip()
        if not q:
            return 0
        _ask_once(q, conn, args.show_sql, args.log)


def _ask_once(question: str, conn, show_sql: bool, log: bool = False) -> int:
    res, status = None, "ERROR"
    try:
        res = answer(question, conn, show_sql=show_sql)
        _print(res)
        status = "OK" if res["sql"] else "NO_ANSWER"
        return 0
    except sql_guard.UnsafeSQL as e:
        status = "BLOCKED"
        print(f"Câu SQL do AI sinh ra bị chặn: {e}", file=sys.stderr)
    except llm.AIError as e:
        print(f"Lỗi: {e}", file=sys.stderr)
    except Exception as e:  # lỗi cú pháp SQL sau khi đã sửa, mất kết nối...
        print(f"Lỗi khi chạy truy vấn: {e}", file=sys.stderr)
    finally:
        if log:
            _log(conn, question, res, status)
    return 1


def _log(conn, question: str, res: dict | None, status: str) -> None:
    check = (res or {}).get("kiem_chung") or {}
    try:
        cur = conn.cursor()
        cur.execute("INSERT INTO dwh.ai_qa_log (question, generated_sql, answer, unverified_numbers, model, status) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (question, (res or {}).get("sql"), (res or {}).get("tra_loi"),
                     ", ".join(check.get("unverified", [])) or None, llm.model_name(), status))
        conn.commit()
    except Exception as e:  # thiếu bảng hoặc thiếu quyền ghi: không làm hỏng câu trả lời
        print(f"Không ghi được dwh.ai_qa_log: {e}", file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
