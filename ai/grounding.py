"""Kiểm chứng câu trả lời của AI: mỗi con số AI viết ra phải có trong bảng số liệu nguồn mà nó trích dẫn.

Số trong câu trả lời viết theo kiểu Việt Nam: dấu chấm phân cách hàng nghìn, dấu phẩy thập phân
(99.441 đơn; 6,77%; 13.591.643,70 BRL). Một số khớp nếu bằng một ô trong bảng nguồn sau khi làm tròn
đến đúng số chữ số thập phân AI đã viết. Số nguyên nhỏ (0 đến 12: thứ hạng, "3 bang", tháng) được bỏ qua.
"""
from __future__ import annotations

import re

# Số không dính vào chữ cái (bỏ qua mã như Q01, SP3). Không xét số âm: dấu "-" thường là gạch nối (2017-11).
_NUMBER = re.compile(r"(?<![^\W_])\d+(?:[.,]\d+)*(?![^\W\d_])")
_VI_THOUSANDS = re.compile(r"^-?\d{1,3}(\.\d{3})+(,\d+)?$")
SMALL_INT_LIMIT = 12


def parse_vi_number(token: str) -> tuple[float, int] | None:
    """'13.591.643,70' -> (13591643.7, 2); '6,77' -> (6.77, 2); '99.441' -> (99441, 0).
    Trả về (giá trị, số chữ số thập phân) hoặc None nếu không đọc được."""
    t = token.strip().rstrip(".,")
    if not t:
        return None
    if _VI_THOUSANDS.match(t):
        whole, _, frac = t.replace(".", "").partition(",")
    elif "," in t:
        if t.count(",") > 1 or "." in t:
            return None
        whole, _, frac = t.partition(",")
    elif "." in t:
        # Một dấu chấm không theo nhóm 3 chữ số: coi là dấu thập phân (AI viết kiểu Anh, ví dụ 4.09).
        if t.count(".") > 1:
            return None
        whole, _, frac = t.partition(".")
    else:
        whole, frac = t, ""
    try:
        value = float(f"{whole}.{frac}" if frac else whole)
    except ValueError:
        return None
    return value, len(frac)


def extract_numbers(text: str) -> list[tuple[str, float, int]]:
    """Lấy các số trong một đoạn văn: [(chuỗi gốc, giá trị, số chữ số thập phân), ...]."""
    found = []
    for m in _NUMBER.finditer(text or ""):
        parsed = parse_vi_number(m.group(0))
        if parsed is None:
            continue
        value, decimals = parsed
        if decimals == 0 and 0 <= abs(value) <= SMALL_INT_LIMIT:
            continue
        found.append((m.group(0), value, decimals))
    return found


def source_numbers(tables: list[dict]) -> list[float]:
    """Mọi số có trong các bảng: ô kiểu số, và số nằm trong ô chữ (ví dụ tháng '2017-11' cho 2017 và 11)."""
    nums: list[float] = []
    for t in tables:
        for row in t["rows"]:
            for cell in row:
                if isinstance(cell, bool) or cell is None:
                    continue
                if isinstance(cell, (int, float)):
                    nums.append(float(cell))
                else:
                    nums.extend(float(x) for x in re.findall(r"\d+(?:\.\d+)?", str(cell)))
    return nums


def _matches(value: float, decimals: int, candidates: list[float]) -> bool:
    tol = 0.5 * 10 ** (-decimals) + 1e-9
    for c in candidates:
        if abs(value - c) <= tol or abs(round(c, decimals) - value) <= 1e-9:
            return True
    return False


def unverified_numbers(text: str, tables: list[dict]) -> list[str]:
    """Các số trong text không khớp bất kỳ số nào của tables."""
    candidates = source_numbers(tables)
    return [raw for raw, value, decimals in extract_numbers(text) if not _matches(value, decimals, candidates)]


def check_item(text: str, source_ids: list[str], tables_by_id: dict[str, dict]) -> dict:
    """Kiểm một ý của AI. Trả về {"unknown_sources": [...], "unverified": [...]}.
    Nếu AI không ghi nguồn hoặc ghi mã không tồn tại, số được đối chiếu với mọi bảng nhưng mã sai vẫn bị báo."""
    unknown = [s for s in source_ids if s not in tables_by_id]
    tables = [tables_by_id[s] for s in source_ids if s in tables_by_id] or list(tables_by_id.values())
    return {"unknown_sources": unknown, "unverified": unverified_numbers(text, tables)}
