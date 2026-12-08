"""AI tóm tắt KPI và giải thích xu hướng, biến động trên dữ liệu kho OlistDW.

Cách dùng (từ thư mục gốc repo):
    python -m ai.insight                          lấy KPI từ SQL Server, gọi Claude, in kết quả
    python -m ai.insight --save                   ghi thêm vào dwh.ai_insight để Power BI hiển thị
    python -m ai.insight --out bao_cao_ai.md      ghi kết quả ra file Markdown
    python -m ai.insight --facts-out kpi.json     lưu bảng số liệu đã lấy (để chạy lại không cần SQL Server)
    python -m ai.insight --facts-in kpi.json      dùng bảng số liệu đã lưu thay vì truy vấn SQL Server
    python -m ai.insight --dry-run                chỉ in prompt, không gọi API
"""
from __future__ import annotations

import argparse
import json
import sys
import uuid

from . import facts as facts_mod
from . import grounding, llm

SYSTEM = """Bạn là chuyên viên phân tích BI cho sàn thương mại điện tử Olist (Brazil, dữ liệu 2016-2018).
Người đọc là quản lý vận hành và chăm sóc khách hàng. Họ cần biết: đơn có giao đúng hạn không,
khách chờ bao lâu, và đơn giao trễ có bị đánh giá thấp hơn không.

Bạn nhận các bảng số liệu đã tính sẵn từ kho dữ liệu, mỗi bảng có mã (Q01, Q02, ...).

Quy tắc bắt buộc:
1. Chỉ dùng con số có trong các bảng. Không tự tính số mới (hiệu, tỷ số, phần trăm thay đổi);
   nếu cần so sánh, nêu cả hai con số gốc, ví dụ "4,29 điểm so với 2,57 điểm".
2. Mỗi ý ghi mã bảng đã dùng vào trường nguon.
3. Viết số theo kiểu Việt Nam: dấu chấm phân cách hàng nghìn, dấu phẩy thập phân (99.441 đơn; 6,77%).
   Giữ đúng số chữ số thập phân như trong bảng.
4. Số liệu chỉ cho thấy mối liên hệ, không chứng minh nguyên nhân. Khi giải thích, nói rõ đó là giả thuyết
   và mức độ chắc chắn; điều dữ liệu không đủ để kết luận thì ghi vào han_che.
5. Bỏ qua các tháng có rất ít đơn ở đầu và cuối bộ dữ liệu khi nói về xu hướng.
6. Viết tiếng Việt, ngắn gọn, mỗi ý một hai câu."""

INSTRUCTION = """Dựa trên các bảng số liệu dưới đây, hãy viết:
- tom_tat: 3 đến 5 ý tóm tắt tình hình (KPI chính, xu hướng, điểm đáng chú ý).
- giai_thich: 2 đến 4 vấn đề hoặc biến động đáng chú ý. Mỗi vấn đề có bằng chứng định lượng lấy từ bảng
  và lời giải thích (giả thuyết) kèm mức độ chắc chắn.
- han_che: những điều không kết luận được từ số liệu này.

DỮ LIỆU:
"""

SCHEMA = {
    "type": "object",
    "properties": {
        "tom_tat": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "noi_dung": {"type": "string"},
                    "nguon": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["noi_dung", "nguon"],
                "additionalProperties": False,
            },
        },
        "giai_thich": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "van_de": {"type": "string"},
                    "bang_chung": {"type": "string"},
                    "giai_thich": {"type": "string"},
                    "muc_do_chac_chan": {"type": "string", "enum": ["cao", "trung_binh", "thap"]},
                    "nguon": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["van_de", "bang_chung", "giai_thich", "muc_do_chac_chan", "nguon"],
                "additionalProperties": False,
            },
        },
        "han_che": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["tom_tat", "giai_thich", "han_che"],
    "additionalProperties": False,
}


def build_prompt(facts: dict) -> str:
    tables = [{k: t[k] for k in ("id", "title", "description", "columns", "rows")} for t in facts["tables"]]
    header = f"Batch dữ liệu: {facts.get('batch_id') or 'không rõ'}\n"
    return INSTRUCTION + header + json.dumps(tables, ensure_ascii=False)


def verify(result: dict, facts: dict) -> dict:
    """Gắn kết quả kiểm chứng vào từng ý: result[...][i]["kiem_chung"]."""
    by_id = {t["id"]: t for t in facts["tables"]}
    for item in result["tom_tat"]:
        item["kiem_chung"] = grounding.check_item(item["noi_dung"], item["nguon"], by_id)
    for item in result["giai_thich"]:
        text = " ".join([item["van_de"], item["bang_chung"], item["giai_thich"]])
        item["kiem_chung"] = grounding.check_item(text, item["nguon"], by_id)
    return result


def _flag(check: dict) -> str:
    notes = []
    if check["unverified"]:
        notes.append("số không có trong dữ liệu: " + ", ".join(check["unverified"]))
    if check["unknown_sources"]:
        notes.append("mã nguồn không tồn tại: " + ", ".join(check["unknown_sources"]))
    return f"  ⚠ {'; '.join(notes)}" if notes else ""


def to_markdown(result: dict, facts: dict) -> str:
    lines = [f"# Tóm tắt và giải thích do AI tạo (batch {facts.get('batch_id') or 'không rõ'}, model {llm.model_name()})", ""]
    lines += ["## Tóm tắt", ""]
    for item in result["tom_tat"]:
        lines.append(f"- {item['noi_dung']} _(nguồn: {', '.join(item['nguon'])})_{_flag(item['kiem_chung'])}")
    lines += ["", "## Giải thích các vấn đề đáng chú ý", ""]
    for i, item in enumerate(result["giai_thich"], 1):
        lines += [f"### {i}. {item['van_de']}", "",
                  f"- **Bằng chứng:** {item['bang_chung']}",
                  f"- **Giải thích:** {item['giai_thich']}",
                  f"- **Mức độ chắc chắn:** {item['muc_do_chac_chan']}; nguồn: {', '.join(item['nguon'])}"
                  f"{_flag(item['kiem_chung'])}", ""]
    lines += ["## Hạn chế", ""] + [f"- {x}" for x in result["han_che"]]
    lines += ["", "## Số liệu nguồn", ""]
    for t in facts["tables"]:
        lines += [f"**{t['id']}. {t['title']}**: {t['description']}", "",
                  "| " + " | ".join(t["columns"]) + " |", "|" + "---|" * len(t["columns"])]
        lines += ["| " + " | ".join("" if v is None else str(v) for v in row) + " |" for row in t["rows"]]
        lines.append("")
    return "\n".join(lines)


def save_to_db(conn, result: dict, facts: dict) -> str:
    run_id = str(uuid.uuid4())
    rows = []
    for i, item in enumerate(result["tom_tat"], 1):
        rows.append(("tom_tat", i, None, item["noi_dung"], None, None, item["nguon"], item["kiem_chung"]))
    for i, item in enumerate(result["giai_thich"], 1):
        rows.append(("giai_thich", i, item["van_de"], item["giai_thich"], item["bang_chung"],
                     item["muc_do_chac_chan"], item["nguon"], item["kiem_chung"]))
    for i, text in enumerate(result["han_che"], 1):
        rows.append(("han_che", i, None, text, None, None, [], {"unverified": []}))
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO dwh.ai_insight (run_id, batch_id, model, section, sort_order, title, content, evidence, "
        "confidence, source_ids, unverified_numbers) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(run_id, facts.get("batch_id"), llm.model_name(), sec, order, title, content, evidence, conf,
          ",".join(src), ", ".join(check["unverified"]) or None)
         for sec, order, title, content, evidence, conf, src, check in rows],
    )
    conn.commit()
    return run_id


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="AI tóm tắt và giải thích KPI của kho OlistDW")
    ap.add_argument("--facts-in", help="đọc bảng số liệu từ file JSON thay vì SQL Server")
    ap.add_argument("--facts-out", help="lưu bảng số liệu đã lấy ra file JSON")
    ap.add_argument("--out", help="ghi kết quả ra file Markdown")
    ap.add_argument("--save", action="store_true", help="ghi kết quả vào dwh.ai_insight")
    ap.add_argument("--dry-run", action="store_true", help="chỉ in prompt, không gọi API")
    args = ap.parse_args(argv)

    conn = None
    if args.facts_in:
        facts = facts_mod.load(args.facts_in)
    else:
        from . import db
        conn = db.connect()
        facts = facts_mod.collect(conn)
    if args.facts_out:
        facts_mod.save(facts, args.facts_out)

    prompt = build_prompt(facts)
    if args.dry_run:
        print(SYSTEM, "\n\n", prompt, sep="")
        return 0

    try:
        result = verify(llm.call_json(SYSTEM, prompt, SCHEMA, effort="medium"), facts)
    except llm.AIError as e:
        print(f"Lỗi: {e}", file=sys.stderr)
        return 1

    md = to_markdown(result, facts)
    print(md)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(md)
    if args.save:
        if conn is None:
            from . import db
            conn = db.connect()
        run_id = save_to_db(conn, result, facts)
        print(f"\nĐã ghi vào dwh.ai_insight, run_id = {run_id}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
