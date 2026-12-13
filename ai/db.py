"""Kết nối SQL Server OlistDW (chỉ đọc là chính; riêng insight.py --save ghi vào dwh.ai_insight).

Cấu hình bằng biến môi trường:
    OLIST_SQL_SERVER    tên máy chủ, mặc định localhost\\SQLEXPRESS
    OLIST_SQL_DATABASE  mặc định OlistDW
    OLIST_SQL_DRIVER    mặc định "ODBC Driver 18 for SQL Server"
    OLIST_SQL_USER / OLIST_SQL_PASSWORD  nếu có thì đăng nhập SQL, không thì Windows Authentication
"""
from __future__ import annotations

import datetime
import decimal
import os


class SqlError(RuntimeError):
    """SQL Server từ chối câu lệnh (sai cú pháp, sai tên cột...). ask.py dùng để cho AI tự sửa SQL."""


def connect(autocommit: bool = False):
    import pyodbc  # nạp muộn để phần kiểm thử offline không cần pyodbc

    server = os.environ.get("OLIST_SQL_SERVER", r"localhost\SQLEXPRESS")
    database = os.environ.get("OLIST_SQL_DATABASE", "OlistDW")
    driver = os.environ.get("OLIST_SQL_DRIVER", "ODBC Driver 18 for SQL Server")
    if os.environ.get("OLIST_SQL_USER"):
        auth = f"UID={os.environ['OLIST_SQL_USER']};PWD={os.environ.get('OLIST_SQL_PASSWORD', '')}"
    else:
        auth = "Trusted_Connection=yes"
    return pyodbc.connect(
        f"DRIVER={{{driver}}};SERVER={server};DATABASE={database};{auth};TrustServerCertificate=yes",
        autocommit=autocommit,
    )


def _plain(value):
    """Đổi Decimal, ngày giờ sang kiểu JSON được."""
    if isinstance(value, decimal.Decimal):
        return float(value)
    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()
    return value


def query(conn, sql: str, max_rows: int | None = None) -> dict:
    """Chạy một câu SELECT, trả về {"columns": [...], "rows": [[...], ...], "truncated": bool}.
    Luôn rollback sau khi đọc để không giữ khoá và không để lại thay đổi nào."""
    cur = conn.cursor()
    try:
        try:
            cur.execute(sql)
        except Exception as e:
            # pyodbc.ProgrammingError (42xxx: sai cú pháp, sai tên cột) là lỗi của câu lệnh, không phải lỗi kết nối.
            if type(e).__name__ == "ProgrammingError":
                raise SqlError(str(e)) from e
            raise
        columns = [c[0] for c in cur.description]
        if max_rows is None:
            raw = cur.fetchall()
            truncated = False
        else:
            raw = cur.fetchmany(max_rows + 1)
            truncated = len(raw) > max_rows
            raw = raw[:max_rows]
        rows = [[_plain(v) for v in r] for r in raw]
        return {"columns": columns, "rows": rows, "truncated": truncated}
    finally:
        cur.close()
        if not conn.autocommit:
            conn.rollback()


def latest_success_batch(conn) -> str | None:
    r = query(conn, "SELECT TOP (1) batch_id FROM audit.etl_batch WHERE status = 'SUCCESS' ORDER BY batch_seq DESC")
    return r["rows"][0][0] if r["rows"] else None
