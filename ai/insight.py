"""AI tóm tắt KPI, trả lời 10 câu hỏi nghiệp vụ và giải thích xu hướng, biến động trên kho OlistDW.

Cách dùng (từ thư mục gốc repo):
    python -m ai.insight                          lấy KPI từ SQL Server, gọi Gemini, in kết quả
    python -m ai.insight --save                   ghi thêm vào dwh.ai_insight để Power BI hiển thị
    python -m ai.insight --out bao_cao_ai.md      ghi kết quả ra file Markdown
    python -m ai.insight --facts-out kpi.json     lưu bảng số liệu đã lấy (để chạy lại không cần SQL Server)
    python -m ai.insight --facts-in kpi.json      dùng bảng số liệu đã lưu thay vì truy vấn SQL Server
    python -m ai.insight --prompt-style zero_shot dùng prompt không có ví dụ và quy trình (để so sánh)
    python -m ai.insight --focus "Tỷ lệ trễ tăng vọt tháng 03/2018"   giải thích một vấn đề trên dashboard
    python -m ai.insight --no-repair              không gọi lại AI để tự sửa số sai
    python -m ai.insight --dry-run                chỉ in prompt, không gọi API

Kỹ thuật prompt (xem ai/README.md): role prompting, grounding bằng bảng KPI có mã, one-shot, chain-of-thought
có cấu trúc (trường lap_luan), structured output (JSON schema), prompt chaining và tự sửa (self-correction).
"""
from __future__ import annotations

import argparse
import json
import sys
import uuid

from . import facts as facts_mod
from . import grounding, llm

PROMPT_STYLES = ("one_shot_cot", "zero_shot")

ROLE = """<vai_tro>
Bạn là chuyên viên phân tích BI cho sàn thương mại điện tử Olist (Brazil, dữ liệu 2016-2018).
</vai_tro>
<nguoi_doc>
Quản lý vận hành, phân tích logistics và chăm sóc khách hàng. Họ cần biết: đơn có giao đúng hạn không,
khách chờ bao lâu, và đơn giao trễ có bị đánh giá thấp hơn không. Viết ngắn, rõ, có số.
</nguoi_doc>"""

RULES = """<quy_tac>
Bạn nhận các bảng số liệu đã tính sẵn từ kho dữ liệu, mỗi bảng có mã (Q01, Q02, ...) và danh sách câu hỏi
nghiệp vụ (BQ01..BQ10) mà bảng đó trả lời.
1. Chỉ dùng con số có trong các bảng. Không tự tính số mới (hiệu, tỷ số, phần trăm thay đổi);
   nếu cần so sánh, nêu cả hai con số gốc, ví dụ "4,29 điểm so với 2,57 điểm". Bảng Q10 đã có sẵn mức thay đổi.
2. Mỗi ý ghi mã bảng đã dùng vào trường nguon.
3. Viết số theo kiểu Việt Nam: dấu chấm phân cách hàng nghìn, dấu phẩy thập phân (99.441 đơn; 6,77%).
   Giữ đúng số chữ số thập phân như trong bảng.
4. Số liệu chỉ cho thấy mối liên hệ, không chứng minh nguyên nhân. Khi giải thích, nói rõ đó là giả thuyết
   và mức độ chắc chắn; điều dữ liệu không đủ để kết luận thì ghi vào han_che.
5. Bỏ qua các tháng có rất ít đơn ở đầu và cuối bộ dữ liệu khi nói về xu hướng.
6. Viết tiếng Việt, ngắn gọn, mỗi ý một hai câu.
</quy_tac>"""

# Chain-of-thought có cấu trúc: các bước cố định, kết quả ghi vào trường lap_luan để người đọc kiểm tra.
PROCESS = """<quy_trinh_phan_tich>
Trước khi viết, làm lần lượt các bước sau. Ghi 2-4 bước chính đã làm vào trường lap_luan của mỗi vấn đề:
1. Đọc Q01, Q02, Q09 để nắm quy mô và KPI chính.
2. Trả lời từng câu hỏi BQ01..BQ10 bằng các bảng có cùng mã BQ.
3. Tìm bất thường: tháng có thay_doi_diem_pct lớn ở Q10; bang có tỷ lệ trễ hoặc tỷ trọng đơn trễ cao ở Q04;
   danh mục, người bán khác thường ở Q07, Q14.
4. Với mỗi bất thường, tìm bảng khác xác nhận hoặc phản bác: Q05, Q12 cho đánh giá; Q06 cho bước nào kéo dài;
   Q13 cho cùng bang và khác bang; Q11 cho mức độ trễ.
5. Nêu giả thuyết, nói rõ đây là mối liên hệ, không phải nguyên nhân; chọn mức độ chắc chắn theo số bảng
   ủng hộ và cỡ mẫu (số đơn).
6. Ghi những gì dữ liệu không trả lời được vào han_che.
</quy_trinh_phan_tich>"""

# One-shot: một ví dụ trên bảng giả QX để model học HÌNH THỨC, không chép số.
EXAMPLE = """<vi_du>
Ví dụ chỉ để học cách trình bày; KHÔNG dùng số hay mã QX trong ví dụ này.
Bảng QX: [{"nhom": "Đúng hạn", "diem_tb": 4,30, "so_don": 50.000}, {"nhom": "Trễ trên 7 ngày", "diem_tb": 1,90, "so_don": 1.500}]
Một mục giai_thich tốt:
{"van_de": "Đơn trễ nhiều có điểm đánh giá thấp hơn hẳn",
 "bang_chung": "Điểm trung bình 1,90 ở nhóm trễ trên 7 ngày so với 4,30 ở nhóm đúng hạn (QX).",
 "giai_thich": "Giả thuyết: khách chờ quá lâu nên đánh giá thấp. Điểm còn phụ thuộc chất lượng sản phẩm nên đây là mối liên hệ, chưa phải nguyên nhân.",
 "lap_luan": ["So điểm của nhóm trễ nặng với nhóm đúng hạn trong QX", "Kiểm tra cỡ mẫu: nhóm trễ có 1.500 đơn, đủ lớn để so sánh"],
 "muc_do_chac_chan": "trung_binh", "nguon": ["QX"]}
Một mục tra_loi_cau_hoi tốt:
{"ma": "BQ07", "tra_loi": "Đơn trễ trên 7 ngày được 1,90 điểm, đơn đúng hạn 4,30 điểm (QX).", "nguon": ["QX"]}
</vi_du>"""

SYSTEMS = {
    "one_shot_cot": "\n\n".join([ROLE, RULES, PROCESS, EXAMPLE]),
    "zero_shot": "\n\n".join([ROLE, RULES]),
}

INSTRUCTION = """Dựa trên các bảng số liệu dưới đây, hãy viết:
- tom_tat: 3 đến 5 ý tóm tắt tình hình (KPI chính, xu hướng, điểm đáng chú ý).
- tra_loi_cau_hoi: trả lời đủ 10 câu hỏi nghiệp vụ BQ01..BQ10 (mỗi câu một mục, đúng thứ tự), mỗi câu 1-2 câu có số.
- giai_thich: 2 đến 4 vấn đề hoặc biến động đáng chú ý. Mỗi vấn đề có bằng chứng định lượng lấy từ bảng,
  lời giải thích (giả thuyết) kèm mức độ chắc chắn, và các bước lập luận ngắn (lap_luan).
- han_che: những điều không kết luận được từ số liệu này.
"""

_SOURCES = {"type": "array", "items": {"type": "string"}}

SCHEMA = {
    "type": "object",
    "properties": {
        "tom_tat": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"noi_dung": {"type": "string"}, "nguon": _SOURCES},
                "required": ["noi_dung", "nguon"],
                "additionalProperties": False,
            },
        },
        "tra_loi_cau_hoi": {
            "type": "array",
            "minItems": 10,
            "maxItems": 10,
            "items": {
                "type": "object",
                "properties": {
                    "ma": {"type": "string", "enum": list(facts_mod.BUSINESS_QUESTIONS)},
                    "tra_loi": {"type": "string"},
                    "nguon": _SOURCES,
                },
                "required": ["ma", "tra_loi", "nguon"],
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
                    "lap_luan": {"type": "array", "items": {"type": "string"}},
                    "muc_do_chac_chan": {"type": "string", "enum": ["cao", "trung_binh", "thap"]},
                    "nguon": _SOURCES,
                },
                "required": ["van_de", "bang_chung", "giai_thich", "lap_luan", "muc_do_chac_chan", "nguon"],
                "additionalProperties": False,
            },
        },
        "han_che": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["tom_tat", "tra_loi_cau_hoi", "giai_thich", "han_che"],
    "additionalProperties": False,
}


def build_prompt(facts: dict, focus: str | None = None) -> str:
    tables = [{k: t[k] for k in ("id", "title", "description", "bq", "columns", "rows") if k in t}
              for t in facts["tables"]]
    questions = "\n".join(f"{code}. {text}" for code, text in facts_mod.BUSINESS_QUESTIONS.items())
    parts = [INSTRUCTION, f"<cau_hoi_nghiep_vu>\n{questions}\n</cau_hoi_nghiep_vu>"]
    if focus:
        parts.append(f"<cau_hoi_trong_tam>\nNgười xem dashboard hỏi: \"{focus}\". Mục giai_thich ĐẦU TIÊN phải "
                     f"trả lời đúng vấn đề này bằng số liệu trong bảng.\n</cau_hoi_trong_tam>")
    parts.append(f"<du_lieu batch=\"{facts.get('batch_id') or 'không rõ'}\">\n"
                 + json.dumps(tables, ensure_ascii=False) + "\n</du_lieu>")
    return "\n\n".join(parts)


def _items(result: dict):
    """(phần, chỉ số, văn bản cần kiểm, nguồn) của mọi ý có số liệu."""
    for i, it in enumerate(result.get("tom_tat", [])):
        yield "tom_tat", i, it["noi_dung"], it["nguon"]
    for i, it in enumerate(result.get("tra_loi_cau_hoi", [])):
        yield "tra_loi_cau_hoi", i, it["tra_loi"], it["nguon"]
    for i, it in enumerate(result.get("giai_thich", [])):
        yield "giai_thich", i, " ".join([it["van_de"], it["bang_chung"], it["giai_thich"], *it["lap_luan"]]), it["nguon"]


def verify(result: dict, facts: dict) -> dict:
    """Gắn kết quả kiểm chứng vào từng ý: result[phần][i]["kiem_chung"]."""
    by_id = {t["id"]: t for t in facts["tables"]}
    for section, i, text, sources in _items(result):
        result[section][i]["kiem_chung"] = grounding.check_item(text, sources, by_id)
    return result


def problems(result: dict) -> list[str]:
    """Danh sách ý có số không khớp hoặc mã nguồn sai (để gửi lại cho AI tự sửa)."""
    out = []
    for section, i, text, _ in _items(result):
        check = result[section][i]["kiem_chung"]
        if check["unverified"] or check["unknown_sources"]:
            out.append(f"- {section}[{i}]: \"{text[:200]}\" | số không có trong bảng: {check['unverified']}"
                       f" | mã nguồn không tồn tại: {check['unknown_sources']}")
    return out


def _strip_checks(result: dict) -> dict:
    clean = json.loads(json.dumps(result, ensure_ascii=False))
    for section in ("tom_tat", "tra_loi_cau_hoi", "giai_thich"):
        for it in clean.get(section, []):
            it.pop("kiem_chung", None)
    return clean


def repair_prompt(prompt: str, result: dict, issues: list[str]) -> str:
    return (prompt + "\n\n<ket_qua_lan_truoc>\n" + json.dumps(_strip_checks(result), ensure_ascii=False)
            + "\n</ket_qua_lan_truoc>\n\n<phan_hoi_kiem_chung>\nBộ kiểm chứng tự động phát hiện các ý sau dùng số "
            "không có trong bảng nguồn hoặc ghi mã nguồn sai:\n" + "\n".join(issues)
            + "\nHãy trả lại TOÀN BỘ kết quả theo đúng schema. Chỉ sửa các ý bị nêu: thay bằng đúng con số có trong "
            "bảng, hoặc bỏ con số đó và nêu hai số gốc. Giữ nguyên các ý khác.\n</phan_hoi_kiem_chung>")


def generate(facts: dict, prompt_style: str = "one_shot_cot", focus: str | None = None,
             repair: bool = True) -> tuple[dict, int]:
    """Gọi AI, kiểm chứng, tự sửa tối đa 1 lần. Trả về (kết quả đã kiểm chứng, số lần gọi)."""
    system, prompt = SYSTEMS[prompt_style], build_prompt(facts, focus)
    llm.last_usage.clear()
    result = verify(llm.call_json(system, prompt, SCHEMA, effort="high", max_tokens=32000), facts)
    issues = problems(result)
    if not (repair and issues):
        return result, 1
    print(f"Kiểm chứng phát hiện {len(issues)} ý có số không khớp, gọi lại AI để tự sửa...", file=sys.stderr)
    fixed = verify(llm.call_json(system, repair_prompt(prompt, result, issues), SCHEMA, effort="high",
                                 max_tokens=32000), facts)
    return (fixed, 2) if len(problems(fixed)) <= len(issues) else (result, 2)


def _flag(check: dict) -> str:
    notes = []
    if check["unverified"]:
        notes.append("số không có trong dữ liệu: " + ", ".join(check["unverified"]))
    if check["unknown_sources"]:
        notes.append("mã nguồn không tồn tại: " + ", ".join(check["unknown_sources"]))
    return f"  ⚠ {'; '.join(notes)}" if notes else ""


def to_markdown(result: dict, facts: dict, prompt_style: str = "one_shot_cot", attempt: int = 1,
                focus: str | None = None) -> str:
    lines = [f"# Tóm tắt và giải thích do AI tạo (batch {facts.get('batch_id') or 'không rõ'})", "",
             f"Model: {llm.model_name()} ({llm.PROVIDER}); kiểu prompt: {prompt_style}; số lần gọi: {attempt}"
             + (f"; câu hỏi trọng tâm: {focus}" if focus else ""), ""]
    lines += ["## Tóm tắt", ""]
    for item in result["tom_tat"]:
        lines.append(f"- {item['noi_dung']} _(nguồn: {', '.join(item['nguon'])})_{_flag(item['kiem_chung'])}")
    lines += ["", "## Trả lời 10 câu hỏi nghiệp vụ", "", "| Mã | Câu hỏi | Trả lời | Nguồn |", "|---|---|---|---|"]
    for item in result["tra_loi_cau_hoi"]:
        question = facts_mod.BUSINESS_QUESTIONS.get(item["ma"], "")
        lines.append(f"| {item['ma']} | {question} | {item['tra_loi']}{_flag(item['kiem_chung'])} | "
                     f"{', '.join(item['nguon'])} |")
    lines += ["", "## Giải thích các vấn đề đáng chú ý", ""]
    for i, item in enumerate(result["giai_thich"], 1):
        lines += [f"### {i}. {item['van_de']}", "",
                  f"- **Bằng chứng:** {item['bang_chung']}",
                  f"- **Giải thích:** {item['giai_thich']}",
                  "- **Các bước lập luận:** " + " → ".join(item["lap_luan"]),
                  f"- **Mức độ chắc chắn:** {item['muc_do_chac_chan']}; nguồn: {', '.join(item['nguon'])}"
                  f"{_flag(item['kiem_chung'])}", ""]
    lines += ["## Hạn chế", ""] + [f"- {x}" for x in result["han_che"]]
    lines += ["", "## Số liệu nguồn", ""]
    for t in facts["tables"]:
        bq = f" (trả lời {', '.join(t['bq'])})" if t.get("bq") else ""
        lines += [f"**{t['id']}. {t['title']}**{bq}: {t['description']}", "",
                  "| " + " | ".join(t["columns"]) + " |", "|" + "---|" * len(t["columns"])]
        lines += ["| " + " | ".join("" if v is None else str(v) for v in row) + " |" for row in t["rows"]]
        lines.append("")
    return "\n".join(lines)


def rows_for_db(result: dict) -> list[tuple]:
    """(section, sort_order, title, content, evidence, confidence, source_ids, check, reasoning)."""
    rows = []
    for i, item in enumerate(result["tom_tat"], 1):
        rows.append(("tom_tat", i, None, item["noi_dung"], None, None, item["nguon"], item["kiem_chung"], None))
    order = list(facts_mod.BUSINESS_QUESTIONS)
    for item in result["tra_loi_cau_hoi"]:
        code = item["ma"]
        rows.append(("cau_hoi", order.index(code) + 1 if code in order else 99,
                     f"{code}. {facts_mod.BUSINESS_QUESTIONS.get(code, '')}", item["tra_loi"], None, None,
                     item["nguon"], item["kiem_chung"], None))
    for i, item in enumerate(result["giai_thich"], 1):
        rows.append(("giai_thich", i, item["van_de"], item["giai_thich"], item["bang_chung"],
                     item["muc_do_chac_chan"], item["nguon"], item["kiem_chung"], "\n".join(item["lap_luan"])))
    for i, text in enumerate(result["han_che"], 1):
        rows.append(("han_che", i, None, text, None, None, [], {"unverified": []}, None))
    return rows


def save_to_db(conn, result: dict, facts: dict, prompt_style: str, attempt: int) -> str:
    run_id = str(uuid.uuid4())
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO dwh.ai_insight (run_id, batch_id, model, section, sort_order, title, content, evidence, "
        "confidence, source_ids, unverified_numbers, reasoning, prompt_style, attempt) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(run_id, facts.get("batch_id"), llm.model_name(), sec, order, title, content, evidence, conf,
          ",".join(src), ", ".join(check["unverified"]) or None, reasoning, prompt_style, attempt)
         for sec, order, title, content, evidence, conf, src, check, reasoning in rows_for_db(result)],
    )
    conn.commit()
    return run_id


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="AI tóm tắt và giải thích KPI của kho OlistDW")
    ap.add_argument("--facts-in", help="đọc bảng số liệu từ file JSON thay vì SQL Server")
    ap.add_argument("--facts-out", help="lưu bảng số liệu đã lấy ra file JSON")
    ap.add_argument("--out", help="ghi kết quả ra file Markdown")
    ap.add_argument("--save", action="store_true", help="ghi kết quả vào dwh.ai_insight")
    ap.add_argument("--prompt-style", choices=PROMPT_STYLES, default="one_shot_cot",
                    help="one_shot_cot (mặc định) hoặc zero_shot để so sánh")
    ap.add_argument("--focus", help="một vấn đề trên dashboard cần AI giải thích trước tiên")
    ap.add_argument("--no-repair", action="store_true", help="không gọi lại AI để tự sửa số không khớp")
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

    if args.dry_run:
        print(SYSTEMS[args.prompt_style], "\n\n", build_prompt(facts, args.focus), sep="")
        return 0

    try:
        result, attempt = generate(facts, args.prompt_style, args.focus, repair=not args.no_repair)
    except llm.AIError as e:
        print(f"Lỗi: {e}", file=sys.stderr)
        return 1

    md = to_markdown(result, facts, args.prompt_style, attempt, args.focus)
    print(md)
    if llm.last_usage:
        print(f"\nToken lần gọi cuối: vào {llm.last_usage['input']}, ra {llm.last_usage['output']}, "
              f"suy nghĩ {llm.last_usage['thinking']}", file=sys.stderr)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(md)
    if args.save:
        if conn is None:
            from . import db
            conn = db.connect()
        run_id = save_to_db(conn, result, facts, args.prompt_style, attempt)
        print(f"Đã ghi vào dwh.ai_insight, run_id = {run_id}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
