"""Sinh lại powerbi/OlistDW.Report/report.json: 8 trang, mỗi trang trả lời một nhóm câu hỏi nghiệp vụ BQ01..BQ10.

Chạy (đóng Power BI Desktop trước):  python powerbi\\tools\\build_report.py
Script GHI ĐÈ report.json. Nếu đã chỉnh giao diện trong Power BI Desktop (màu, định dạng có điều kiện,
drill-through...) thì đừng chạy lại, hoặc chạy rồi làm lại các bước chỉnh tay ở powerbi/README.md.

Trang                         Câu hỏi nghiệp vụ
1. Tổng quan                  BQ01, BQ02, BQ06 (KPI chính, xu hướng theo tháng, trạng thái, bang)
2. Giao hàng                  BQ02, BQ03, BQ04, BQ05, BQ08
3. Đánh giá khách hàng        BQ06, BQ07
4. Danh mục & Người bán       BQ09
5. Chất lượng dữ liệu         BQ10
6. Chi tiết đơn hàng          đối chiếu từng đơn (đặt làm trang drill-through trong Desktop)
7. AI tóm tắt & giải thích    AI trả lời BQ01..BQ10, tóm tắt, giải thích biến động
8. AI hỏi đáp                 nhật ký hỏi đáp bằng ngôn ngữ tự nhiên
"""
from __future__ import annotations

import hashlib
import json
import pathlib

REPORT = pathlib.Path(__file__).resolve().parents[1] / "OlistDW.Report" / "report.json"
FOE, FOI, AI = "fact_order_experience", "fact_order_item", "ai_insight"


class F:
    """Một trường trong model: cột hoặc measure."""

    def __init__(self, table: str, name: str, measure: bool):
        self.table, self.name, self.measure = table, name, measure

    @property
    def ref(self) -> str:
        return f"{self.table}.{self.name}"


def c(table, name):
    return F(table, name, False)


def m(table, name):
    return F(table, name, True)


def _lit(value):
    return {"expr": {"Literal": {"Value": value}}}


def _name(*parts) -> str:
    return hashlib.md5("|".join(map(str, parts)).encode("utf-8")).hexdigest()[:20]


def visual(page, vtype, x, y, w, h, roles=None, title=None, order=None, objects=None):
    """roles: {"Category": [F...], "Y": [F...], ...}; order: (F, "desc"|"asc") hoặc danh sách các cặp đó."""
    roles = roles or {}
    orders = [order] if isinstance(order, tuple) else (order or [])
    fields = [f for fs in roles.values() for f in fs]
    for f, _ in orders:
        if f.ref not in {x.ref for x in fields}:
            fields.append(f)
    alias = {}
    for f in fields:
        alias.setdefault(f.table, f"t{len(alias)}")
    select, seen = [], set()
    for f in fields:
        if f.ref in seen:
            continue
        seen.add(f.ref)
        kind = "Measure" if f.measure else "Column"
        select.append({kind: {"Expression": {"SourceRef": {"Source": alias[f.table]}}, "Property": f.name},
                       "Name": f.ref})
    sv = {"visualType": vtype, "drillFilterOtherVisuals": True}
    if roles:
        sv["projections"] = {role: [{"queryRef": f.ref} for f in fs] for role, fs in roles.items()}
        query = {"Version": 2, "From": [{"Name": a, "Entity": t, "Type": 0} for t, a in alias.items()],
                 "Select": select}
        if orders:
            query["OrderBy"] = [{"Direction": 2 if direction == "desc" else 1,
                                 "Expression": {"Measure" if f.measure else "Column": {
                                     "Expression": {"SourceRef": {"Source": alias[f.table]}}, "Property": f.name}}}
                                for f, direction in orders]
        sv["prototypeQuery"] = query
    if objects:
        sv["objects"] = objects
    if title:
        sv["vcObjects"] = {"title": [{"properties": {"show": _lit("true"), "text": _lit(f"'{title}'")}}],
                           "subTitle": [{"properties": {"show": _lit("false")}}]}
        if vtype == "card":
            sv.setdefault("objects", {})["categoryLabels"] = [{"properties": {"show": _lit("false")}}]
        if vtype == "slicer":
            sv.setdefault("objects", {})["header"] = [{"properties": {"show": _lit("false")}}]
    pos = {"x": x, "y": y, "z": 0, "width": w, "height": h}
    cfg = {"name": _name(page, vtype, x, y), "layouts": [{"id": 0, "position": pos}], "singleVisual": sv}
    return {**pos, "config": json.dumps(cfg, ensure_ascii=False), "filters": "[]"}


def text(page, x, y, w, h, title, subtitle=None):
    paragraphs = [{"textRuns": [{"value": title, "textStyle": {"fontWeight": "bold", "fontSize": "16pt"}}]}]
    if subtitle:
        paragraphs.append({"textRuns": [{"value": subtitle, "textStyle": {"fontSize": "10pt", "color": "#605E5C"}}]})
    return visual(page, "textbox", x, y, w, h, objects={"general": [{"properties": {"paragraphs": paragraphs}}]})


def slicer(page, x, field, title, w=150):
    mode = {"data": [{"properties": {"mode": _lit("'Dropdown'")}}]}
    return visual(page, "slicer", x, 10, w, 60, {"Values": [field]}, title, objects=mode)


def cards(page, measures, y=80):
    """6 thẻ KPI một hàng, mỗi thẻ rộng 200."""
    return [visual(page, "card", 10 + 210 * i, y, 200, 110, {"Values": [f]}, title)
            for i, (f, title) in enumerate(measures)]


def section(i, name, visuals):
    return {"config": "{}", "displayName": name, "displayOption": 1, "filters": "[]", "height": 720.0,
            "name": f"ReportSection{i}", "ordinal": i - 1, "visualContainers": visuals, "width": 1280.0}


# Trường dùng nhiều lần
YEAR, QUARTER, MONTH = c("dim_date", "calendar_year"), c("dim_date", "year_quarter"), c("dim_date", "year_month")
STATE = c("dim_geography", "state_code")
STATUS_GROUP, STATUS = c("dim_order_status", "status_group"), c("dim_order_status", "status_label")
OUTCOME = c("dim_delivery_outcome", "outcome_label")
CATEGORY = c("dim_product", "category_name_english")
SELLER, SELLER_STATE = c("dim_seller", "seller_id"), c("dim_geography_seller", "seller_state_code")
ROUTE = c(FOI, "Tuyến giao")
SCORE = c(FOE, "representative_review_score")


def M(name):
    return m(FOE, name)


def MI(name):
    return m(FOI, name)


def page1():
    p = "p1"
    return [
        text(p, 10, 10, 640, 60, "1. Tổng quan đơn hàng Olist",
             "BQ01 số đơn, đơn đã giao · BQ02 tỷ lệ trễ theo tháng · BQ06 tỷ lệ có đánh giá"),
        slicer(p, 660, YEAR, "Năm", 140), slicer(p, 810, STATE, "Bang của khách", 140),
        slicer(p, 960, STATUS_GROUP, "Nhóm trạng thái", 150), slicer(p, 1120, OUTCOME, "Kết quả giao", 150),
        *cards(p, [(M("Số đơn"), "Số đơn"), (M("Số đơn đã giao"), "Số đơn đã giao"),
                   (M("Tỷ lệ giao trễ"), "Tỷ lệ giao trễ"), (M("Số ngày giao TB"), "Số ngày chờ TB"),
                   (M("Điểm đánh giá TB"), "Điểm đánh giá TB"), (M("Tỷ lệ có đánh giá"), "Tỷ lệ có đánh giá")]),
        visual(p, "lineClusteredColumnComboChart", 10, 200, 830, 250,
               {"Category": [YEAR, QUARTER, MONTH], "Y": [M("Số đơn")], "Y2": [M("Tỷ lệ giao trễ")]},
               "Số đơn (cột) và tỷ lệ giao trễ (đường) theo tháng mua: bấm mũi tên để drill năm → quý → tháng"),
        visual(p, "donutChart", 850, 200, 420, 250, {"Category": [STATUS], "Y": [M("Số đơn")]},
               "Số đơn theo trạng thái"),
        visual(p, "clusteredColumnChart", 10, 460, 1260, 250,
               {"Category": [STATE], "Y": [M("Số đơn"), M("Số đơn đã giao")]},
               "Số đơn và số đơn đã giao theo bang của khách", order=(M("Số đơn"), "desc")),
    ]


def page2():
    p = "p2"
    return [
        text(p, 10, 10, 800, 60, "2. Giao hàng: đúng hạn, thời gian chờ, bước chậm",
             "BQ02 tỷ lệ trễ · BQ03 số ngày chờ TB/trung vị/P90 · BQ04 thời gian từng bước · BQ05 số ngày trễ · BQ08 bang trễ nhiều"),
        slicer(p, 960, YEAR, "Năm", 150), slicer(p, 1120, STATE, "Bang của khách", 150),
        *cards(p, [(M("Tỷ lệ giao trễ"), "Tỷ lệ giao trễ"), (M("Tỷ lệ đúng hạn"), "Tỷ lệ đúng hạn"),
                   (M("Số ngày giao TB"), "Số ngày chờ TB"), (M("Số ngày giao trung vị"), "Số ngày chờ trung vị"),
                   (M("Số ngày giao P90"), "Số ngày chờ P90"), (M("Số ngày trễ TB"), "Số ngày trễ TB")]),
        visual(p, "lineChart", 10, 200, 620, 250,
               {"Category": [YEAR, QUARTER, MONTH], "Y": [M("Tỷ lệ giao trễ"), M("Tỷ lệ giao trễ tháng trước")]},
               "Tỷ lệ giao trễ theo tháng mua và tháng trước đó"),
        visual(p, "lineChart", 640, 200, 630, 250,
               {"Category": [YEAR, QUARTER, MONTH],
                "Y": [M("Ngày duyệt TB"), M("Ngày chuẩn bị TB"), M("Ngày vận chuyển TB")]},
               "Thời gian từng bước (ngày): duyệt, chuẩn bị hàng, vận chuyển"),
        visual(p, "tableEx", 10, 460, 830, 250,
               {"Values": [STATE, M("Số đơn trễ"), M("Tỷ trọng đơn trễ"), M("Tỷ lệ giao trễ"),
                           M("Số ngày giao TB"), M("Số ngày giao trung vị"), M("Số ngày giao P90")]},
               "Theo bang của khách: số đơn trễ, tỷ trọng trong tổng đơn trễ, thời gian chờ",
               order=(M("Số đơn trễ"), "desc")),
        visual(p, "clusteredColumnChart", 850, 460, 420, 250,
               {"Category": [OUTCOME], "Y": [M("Số ngày trễ TB"), M("Số ngày trễ trung vị"), M("Số đơn trễ")]},
               "Đơn trễ thì trễ bao nhiêu ngày (theo mức trễ)"),
    ]


def page3():
    p = "p3"
    return [
        text(p, 10, 10, 800, 60, "3. Đánh giá khách hàng",
             "BQ06 số đơn có đánh giá, phân bố điểm · BQ07 đơn trễ và đơn đúng hạn được đánh giá khác nhau thế nào"),
        slicer(p, 960, YEAR, "Năm", 150), slicer(p, 1120, STATE, "Bang của khách", 150),
        *cards(p, [(M("Số đơn có đánh giá"), "Số đơn có đánh giá"), (M("Tỷ lệ có đánh giá"), "Tỷ lệ có đánh giá"),
                   (M("Điểm đánh giá TB"), "Điểm đánh giá TB"), (M("Tỷ lệ đánh giá thấp"), "Tỷ lệ đánh giá 1-2 sao"),
                   (M("Điểm TB - giao đúng hạn"), "Điểm TB đơn đúng hạn"), (M("Điểm TB - giao trễ"), "Điểm TB đơn trễ")]),
        visual(p, "columnChart", 10, 200, 620, 250,
               {"Category": [SCORE], "Series": [OUTCOME], "Y": [M("Số đơn")]},
               "Phân bố điểm đánh giá (1-5 sao) theo kết quả giao"),
        visual(p, "clusteredBarChart", 640, 200, 630, 250,
               {"Category": [OUTCOME], "Y": [M("Điểm đánh giá TB")]}, "Điểm đánh giá TB theo kết quả giao"),
        visual(p, "clusteredBarChart", 10, 460, 620, 250,
               {"Category": [OUTCOME], "Y": [M("Tỷ lệ đánh giá thấp")]}, "Tỷ lệ đánh giá 1-2 sao theo kết quả giao"),
        visual(p, "lineChart", 640, 460, 630, 250,
               {"Category": [YEAR, QUARTER, MONTH], "Y": [M("Điểm đánh giá TB"), M("Tỷ lệ có đánh giá")]},
               "Điểm đánh giá TB và tỷ lệ có đánh giá theo tháng mua"),
    ]


def page4():
    p = "p4"
    return [
        text(p, 10, 10, 800, 60, "4. Danh mục & Người bán",
             "BQ09 đơn của một danh mục hoặc người bán được giao ra sao. Một đơn có thể thuộc nhiều nhóm: không cộng số đơn giữa các nhóm."),
        slicer(p, 960, YEAR, "Năm", 150), slicer(p, 1120, SELLER_STATE, "Bang người bán", 150),
        *cards(p, [(MI("Tiền hàng (BRL)"), "Tiền hàng (BRL)"), (MI("Phí vận chuyển (BRL)"), "Phí vận chuyển (BRL)"),
                   (MI("Tỷ lệ phí vận chuyển"), "Tỷ lệ phí vận chuyển"), (MI("Giá trị đơn TB (BRL)"), "Giá trị đơn TB (BRL)"),
                   (MI("Số dòng hàng"), "Số dòng hàng"), (MI("Số người bán"), "Số người bán")]),
        visual(p, "tableEx", 10, 200, 760, 250,
               {"Values": [CATEGORY, M("Số đơn (theo SP/NB)"), M("Tỷ lệ giao trễ (theo SP/NB)"),
                           M("Số ngày giao TB (theo SP/NB)"), M("Điểm đánh giá TB (theo SP/NB)"), MI("Tiền hàng (BRL)")]},
               "Theo danh mục: số đơn, tỷ lệ trễ, số ngày chờ, điểm đánh giá", order=(MI("Tiền hàng (BRL)"), "desc")),
        visual(p, "clusteredBarChart", 780, 200, 490, 250, {"Category": [CATEGORY], "Y": [MI("Tiền hàng (BRL)")]},
               "Tiền hàng theo danh mục", order=(MI("Tiền hàng (BRL)"), "desc")),
        visual(p, "tableEx", 10, 460, 760, 250,
               {"Values": [SELLER, SELLER_STATE, M("Số đơn (theo SP/NB)"), M("Số đơn trễ (theo SP/NB)"),
                           M("Tỷ lệ giao trễ (theo SP/NB)"), M("Điểm đánh giá TB (theo SP/NB)")]},
               "Theo người bán (sắp theo số đơn trễ)", order=(M("Số đơn trễ (theo SP/NB)"), "desc")),
        visual(p, "clusteredColumnChart", 780, 460, 490, 250,
               {"Category": [ROUTE], "Y": [M("Số ngày giao TB (theo SP/NB)")]},
               "Số ngày chờ TB: người bán cùng bang hay khác bang với khách"),
    ]


def page5():
    p = "p5"
    return [
        text(p, 10, 10, 900, 60, "5. Chất lượng dữ liệu",
             "BQ10 bao nhiêu đơn không đủ dữ liệu để tính KPI. Đơn lỗi vẫn giữ trong kho, chỉ bước sai thứ tự không được tính thời gian."),
        slicer(p, 1120, YEAR, "Năm", 150),
        *cards(p, [(M("Số đơn"), "Số đơn"), (M("Số đơn đã giao"), "Số đơn đã giao"),
                   (M("Đơn đủ điều kiện xét giao"), "Đơn đủ điều kiện xét giao"),
                   (M("Đơn đã giao chưa đủ điều kiện"), "Đã giao nhưng thiếu ngày"),
                   (M("Độ phủ dữ liệu giao"), "Độ phủ dữ liệu giao"), (M("Số đơn có lỗi thời gian"), "Đơn có lỗi thời gian")]),
        visual(p, "clusteredBarChart", 10, 200, 620, 250,
               {"Y": [M("Lỗi: giao vận chuyển trước khi duyệt"), M("Lỗi: nhận hàng trước khi giao vận chuyển"),
                      M("Lỗi: duyệt trước khi mua"), M("Lỗi: nhận hàng trước khi mua"),
                      M("Lỗi: ngày dự kiến không hợp lệ")]},
               "Số đơn theo loại lỗi thứ tự thời gian"),
        visual(p, "tableEx", 640, 200, 630, 250,
               {"Values": [STATUS_GROUP, STATUS, M("Số đơn"), M("Số đơn đã giao"), M("Đơn đủ điều kiện xét giao"),
                           M("Số đơn có lỗi thời gian")]},
               "Theo trạng thái đơn", order=(M("Số đơn"), "desc")),
        visual(p, "clusteredColumnChart", 10, 460, 1260, 250, {"Category": [OUTCOME], "Y": [M("Số đơn")]},
               "Số đơn theo kết quả giao (gồm nhóm chưa đủ điều kiện xét giao)"),
    ]


def page6():
    p = "p6"
    cols = [c(FOE, "order_id"), MONTH, STATE, STATUS, OUTCOME, c(FOE, "purchase_ts"), c(FOE, "estimated_ts"),
            c(FOE, "delivered_ts"), c(FOE, "late_days"), SCORE, c(FOE, "quality_issue_count")]
    return [
        text(p, 10, 10, 640, 60, "6. Chi tiết đơn hàng",
             "Xem từng đơn để kiểm tra lại số liệu. Nhấp phải một bang, tháng hoặc kết quả giao ở trang khác → Drill through."),
        slicer(p, 660, YEAR, "Năm", 140), slicer(p, 810, STATE, "Bang của khách", 140),
        slicer(p, 960, OUTCOME, "Kết quả giao", 150), slicer(p, 1120, CATEGORY, "Danh mục", 150),
        *cards(p, [(M("Số đơn"), "Số đơn"), (M("Số đơn trễ"), "Số đơn trễ"), (M("Tỷ lệ giao trễ"), "Tỷ lệ giao trễ"),
                   (M("Số ngày trễ TB"), "Số ngày trễ TB"), (M("Điểm đánh giá TB"), "Điểm đánh giá TB"),
                   (M("Số đơn có lỗi thời gian"), "Đơn có lỗi thời gian")]),
        visual(p, "tableEx", 10, 200, 1260, 510, {"Values": cols}, "Danh sách đơn (sắp theo số ngày trễ)",
               order=(c(FOE, "late_days"), "desc")),
    ]


def page7():
    p = "p7"
    return [
        text(p, 10, 10, 1260, 60, "7. AI tóm tắt và giải thích (Gemini)",
             "Nội dung do AI tạo từ 15 bảng KPI tính sẵn trong kho; mọi con số được tự động đối chiếu với bảng nguồn, số không khớp hiện ở cột 'Số chưa kiểm chứng'."),
        *cards(p, [(m(AI, "AI - batch"), "Batch dữ liệu"), (m(AI, "AI - model"), "Model"),
                   (m(AI, "AI - kiểu prompt"), "Kiểu prompt"), (m(AI, "AI - thời điểm tạo"), "Thời điểm tạo"),
                   (m(AI, "AI - số lần gọi"), "Số lần gọi (2 = đã tự sửa)"),
                   (m(AI, "Số ý chưa kiểm chứng"), "Số ý chưa kiểm chứng")]),
        visual(p, "tableEx", 10, 200, 760, 250,
               {"Values": [c("ai_cau_hoi", "title"), c("ai_cau_hoi", "content"), c("ai_cau_hoi", "source_ids"),
                           c("ai_cau_hoi", "unverified_numbers")]},
               "AI trả lời 10 câu hỏi nghiệp vụ", order=(c("ai_cau_hoi", "title"), "asc")),
        visual(p, "tableEx", 780, 200, 490, 250,
               {"Values": [c(AI, "section"), c(AI, "sort_order"), c(AI, "content"), c(AI, "unverified_numbers")]},
               "Tóm tắt (tom_tat) và hạn chế (han_che)", order=[(c(AI, "section"), "desc"), (c(AI, "sort_order"), "asc")]),
        visual(p, "tableEx", 10, 460, 1260, 250,
               {"Values": [c("ai_giai_thich", "sort_order"), c("ai_giai_thich", "title"), c("ai_giai_thich", "evidence"),
                           c("ai_giai_thich", "content"), c("ai_giai_thich", "reasoning"),
                           c("ai_giai_thich", "confidence"), c("ai_giai_thich", "source_ids"),
                           c("ai_giai_thich", "unverified_numbers")]},
               "Giải thích biến động: bằng chứng, giả thuyết, các bước lập luận, mức độ chắc chắn",
               order=(c("ai_giai_thich", "sort_order"), "asc")),
    ]


def page8():
    p = "p8"
    q = "ai_qa_log"
    return [
        text(p, 10, 10, 1260, 60, "8. AI hỏi đáp bằng ngôn ngữ tự nhiên",
             "Câu hỏi gõ ở `python -m ai.ask --log`: AI viết SQL (đã qua bộ chặn chỉ cho SELECT trên dwh), chạy trên kho rồi trả lời từ kết quả."),
        visual(p, "tableEx", 10, 80, 1260, 630,
               {"Values": [c(q, "asked_at"), c(q, "question"), c(q, "answer"), c(q, "generated_sql"), c(q, "status"),
                           c(q, "unverified_numbers")]},
               "Nhật ký hỏi đáp (mới nhất trước)", order=(c(q, "asked_at"), "desc")),
    ]


PAGES = [("1. Tổng quan", page1), ("2. Giao hàng", page2), ("3. Đánh giá khách hàng", page3),
         ("4. Danh mục & Người bán", page4), ("5. Chất lượng dữ liệu", page5), ("6. Chi tiết đơn hàng", page6),
         ("7. AI tóm tắt & giải thích", page7), ("8. AI hỏi đáp", page8)]


def main() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    report["sections"] = [section(i, name, build()) for i, (name, build) in enumerate(PAGES, 1)]
    cfg = json.loads(report["config"])
    cfg["activeSectionIndex"] = 0
    report["config"] = json.dumps(cfg, ensure_ascii=False)
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Đã ghi {REPORT} ({len(PAGES)} trang, {sum(len(s['visualContainers']) for s in report['sections'])} visual)")


if __name__ == "__main__":
    main()
