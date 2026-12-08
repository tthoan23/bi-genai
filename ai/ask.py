"""Hỏi đáp bằng ngôn ngữ tự nhiên trên kho OlistDW.

Luồng: câu hỏi -> Claude viết một câu SELECT trên schema dwh -> kiểm tra an toàn (sql_guard)
-> chạy trên SQL Server (rollback sau khi đọc) -> Claude trả lời dựa trên kết quả -> kiểm chứng con số.

Cách dùng (từ thư mục gốc repo):
    python -m ai.ask "Bang nào có tỷ lệ giao trễ cao nhất?"
    python -m ai.ask --show-sql "Điểm đánh giá trung bình của đơn trễ trên 7 ngày là bao nhiêu?"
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
Mỗi dimension có dòng Unknown khoá 0.

Quy tắc tính:
- Tỷ lệ trễ (%) = 100.0 * SUM(late_count) / NULLIF(SUM(delivery_eligible_count), 0). Không lấy trung bình của tỷ lệ.
- Tỷ lệ đánh giá thấp (%) = 100.0 * SUM(low_review_order_count) / NULLIF(SUM(reviewed_order_count), 0).
- Điểm đánh giá trung bình = AVG(1.0 * representative_review_score).
- Số ngày chờ = delivery_seconds / 86400.0, chỉ trên đơn có delivery_eligible_count = 1.
- Phân tích theo danh mục, người bán: lấy đơn từ fact_order_item rồi nối sang fact_order_experience theo order_id,
  dùng DISTINCT để không đếm trùng đơn.
- Làm tròn kết quả bằng CAST(... AS decimal(18,2))."""

SQL_SYSTEM = f"""Bạn chuyển câu hỏi tiếng Việt của người dùng thành MỘT câu T-SQL SELECT trên kho dữ liệu dưới đây.
Chỉ đọc các bảng dwh.*, không dùng chú thích, không dùng dấu chấm phẩy. Đặt tên cột kết quả rõ nghĩa
bằng tiếng Việt không dấu. Nếu kết quả có thể nhiều dòng, dùng TOP (50) và ORDER BY phù hợp.
Nếu câu hỏi không trả lời được bằng dữ liệu này, đặt co_the_tra_loi = false và giải thích trong ly_do.

{SCHEMA_DOC}"""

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


def answer(question: str, conn, show_sql: bool = False) -> dict:
    """Trả về {"sql", "result", "tra_loi", "luu_y", "kiem_chung"}; ném llm.AIError hoặc sql_guard.UnsafeSQL."""
    from . import db

    plan = llm.call_json(SQL_SYSTEM, question, SQL_SCHEMA, effort="medium")
    if not plan["co_the_tra_loi"]:
        return {"sql": None, "result": None, "tra_loi": plan["ly_do"], "luu_y": "", "kiem_chung": None}
    sql = sql_guard.check(plan["sql"])
    if show_sql:
        print(f"SQL:\n{sql}\n", file=sys.stderr)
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
    args = ap.parse_args(argv)

    from . import db
    conn = db.connect()
    if args.question:
        return _ask_once(" ".join(args.question), conn, args.show_sql)
    while True:
        q = input("\nCâu hỏi (Enter để thoát): ").strip()
        if not q:
            return 0
        _ask_once(q, conn, args.show_sql)


def _ask_once(question: str, conn, show_sql: bool) -> int:
    try:
        _print(answer(question, conn, show_sql=show_sql))
        return 0
    except sql_guard.UnsafeSQL as e:
        print(f"Câu SQL do AI sinh ra bị chặn: {e}", file=sys.stderr)
    except llm.AIError as e:
        print(f"Lỗi: {e}", file=sys.stderr)
    except Exception as e:  # lỗi cú pháp SQL, mất kết nối...
        print(f"Lỗi khi chạy truy vấn: {e}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
