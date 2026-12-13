"""Giao diện chat (Streamlit) cho phần hỏi đáp: gõ câu hỏi, nhận câu trả lời, SQL và cảnh báo kiểm chứng số.

Chạy từ thư mục gốc repo:
    .venv\\Scripts\\python -m streamlit run ai/chat_app.py
Cần biến môi trường GEMINI_API_KEY và OLIST_SQL_SERVER (giống `python -m ai.ask`).
Mỗi câu hỏi được ghi vào dwh.ai_qa_log nên Refresh Power BI sẽ thấy ở trang 8.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import streamlit as st

from ai import ask, db, llm, sql_guard

st.set_page_config(page_title="Hỏi đáp Olist", page_icon="💬", layout="centered")
st.title("Hỏi đáp dữ liệu Olist")
st.caption("AI sinh câu SELECT trên schema dwh, chạy trên kho, rồi trả lời và kiểm chứng từng con số.")


@st.cache_resource
def get_conn():
    return db.connect()


SAMPLES = [
    "Bang nào có tỷ lệ giao trễ cao nhất?",
    "Điểm đánh giá trung bình của đơn trễ trên 7 ngày so với đơn đúng hạn?",
    "Tỷ lệ giao trễ theo từng quý năm 2018?",
    "Lợi nhuận năm 2018 là bao nhiêu?",
]

with st.sidebar:
    st.subheader("Câu hỏi mẫu")
    picked = None
    for s in SAMPLES:
        if st.button(s, use_container_width=True):
            picked = s
    show_sql = st.toggle("Hiện câu SQL", value=True)
    do_log = st.toggle("Ghi vào dwh.ai_qa_log", value=True)

if "history" not in st.session_state:
    st.session_state.history = []


def render(item: dict) -> None:
    st.markdown(item["text"])
    if item.get("warn"):
        st.warning("⚠ Các số sau không có trong kết quả truy vấn, cần kiểm tra lại: " + ", ".join(item["warn"]))
    if item.get("note"):
        st.caption("Lưu ý: " + item["note"])
    if show_sql and item.get("sql"):
        with st.expander("Câu SQL do AI sinh ra"):
            st.code(item["sql"], language="sql")
    if item.get("table") is not None:
        with st.expander("Bảng kết quả"):
            st.dataframe(item["table"], use_container_width=True)


for turn in st.session_state.history:
    with st.chat_message("user"):
        st.markdown(turn["q"])
    with st.chat_message("assistant"):
        render(turn["a"])

question = st.chat_input("Gõ câu hỏi bằng tiếng Việt...") or picked
if question:
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        conn = get_conn()
        res, status, item = None, "ERROR", {}
        with st.spinner("Đang hỏi AI và chạy truy vấn..."):
            try:
                res = ask.answer(question, conn)
                status = "OK" if res["sql"] else "NO_ANSWER"
                check = res.get("kiem_chung") or {}
                tbl = None
                if res.get("result"):
                    tbl = pd.DataFrame(res["result"]["rows"], columns=res["result"]["columns"])
                item = {"text": res["tra_loi"], "note": res.get("luu_y"), "sql": res["sql"],
                        "warn": check.get("unverified") or [], "table": tbl}
            except sql_guard.UnsafeSQL as e:
                status = "BLOCKED"
                item = {"text": f"Câu SQL do AI sinh ra bị chặn: {e}"}
            except llm.AIError as e:
                item = {"text": f"Lỗi AI: {e}"}
            except Exception as e:  # SQL lỗi sau khi đã sửa, mất kết nối...
                item = {"text": f"Lỗi khi chạy truy vấn: {e}"}
        if do_log:
            ask._log(conn, question, res, status)
        render(item)
    st.session_state.history.append({"q": question, "a": item})
