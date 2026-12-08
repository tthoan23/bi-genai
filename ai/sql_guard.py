"""Chặn câu SQL do AI sinh ra: chỉ cho phép đúng một câu SELECT đọc các bảng trong schema dwh.

Đây là lớp bảo vệ thứ nhất. Lớp thứ hai: ask.py chạy câu lệnh trong transaction rồi rollback.
Nên chạy ask.py bằng một tài khoản SQL chỉ có quyền đọc schema dwh (xem ai/README.md).
"""
from __future__ import annotations

import re


class UnsafeSQL(ValueError):
    pass


_FORBIDDEN = re.compile(
    r"\b(insert|update|delete|merge|drop|alter|create|truncate|exec|execute|grant|revoke|deny|into|"
    r"openrowset|openquery|opendatasource|bulk|waitfor|shutdown|dbcc|backup|restore|use|declare|set|"
    r"kill|reconfigure|xp_\w*|sp_\w*)\b",
    re.IGNORECASE,
)
_TABLE_REF = re.compile(r"\b(?:from|join|apply)\s+([\[\]\w.]+)", re.IGNORECASE)


def _strip_strings(sql: str) -> str:
    """Bỏ nội dung chuỗi '...' để từ khoá nằm trong chuỗi không bị bắt nhầm."""
    return re.sub(r"N?'(?:[^']|'')*'", "''", sql)


def check(sql: str) -> str:
    """Trả về câu SQL đã làm gọn nếu an toàn, ngược lại ném UnsafeSQL."""
    s = sql.strip().rstrip(";").strip()
    if not s:
        raise UnsafeSQL("Câu SQL rỗng.")
    if "--" in s or "/*" in s:
        raise UnsafeSQL("Không cho phép chú thích trong câu SQL.")
    bare = _strip_strings(s)
    if ";" in bare:
        raise UnsafeSQL("Chỉ cho phép một câu lệnh.")
    if not re.match(r"^(select|with)\b", bare, re.IGNORECASE):
        raise UnsafeSQL("Câu lệnh phải bắt đầu bằng SELECT hoặc WITH.")
    bad = _FORBIDDEN.search(bare)
    if bad:
        raise UnsafeSQL(f"Không cho phép từ khoá '{bad.group(0)}'.")

    cte_names = {m.lower() for m in re.findall(r"(?:\bwith|,)\s*(\w+)\s+as\s*\(", bare, re.IGNORECASE)}
    for ref in _TABLE_REF.findall(bare):
        name = ref.replace("[", "").replace("]", "").lower()
        if name.startswith("("):
            continue
        if name in cte_names:
            continue
        if not name.startswith("dwh.") or name.count(".") != 1:
            raise UnsafeSQL(f"Chỉ được đọc bảng trong schema dwh (gặp '{ref}').")
    return s
