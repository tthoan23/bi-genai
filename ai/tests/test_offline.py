"""Kiểm thử không cần SQL Server và không gọi API (Claude và cơ sở dữ liệu được giả lập).
Chạy từ thư mục gốc repo:  python -m unittest discover -s ai/tests -t .
Số liệu trong FACTS chỉ để kiểm thử, không phải kết quả thật của kho."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

from ai import ask, grounding, insight, sql_guard

FACTS = {
    "batch_id": "TEST_001",
    "tables": [
        {"id": "Q01", "title": "KPI tổng quan", "description": "test",
         "columns": ["so_don", "ty_le_tre_pct", "diem_danh_gia_tb"], "rows": [[99441, 6.77, 4.09]]},
        {"id": "Q03", "title": "Theo tháng", "description": "test",
         "columns": ["thang", "so_don", "ty_le_tre_pct"], "rows": [["2017-11", 7544, 14.31], ["2018-03", 7211, 21.36]]},
        {"id": "Q05", "title": "Đánh giá theo kết quả giao", "description": "test",
         "columns": ["outcome_code", "diem_tb"], "rows": [["ON_TIME", 4.29], ["LATE_GT7", 1.71]]},
    ],
}


class NumberParsing(unittest.TestCase):
    def test_vi_formats(self):
        self.assertEqual(grounding.parse_vi_number("13.591.643,70"), (13591643.7, 2))
        self.assertEqual(grounding.parse_vi_number("6,77"), (6.77, 2))
        self.assertEqual(grounding.parse_vi_number("99.441"), (99441.0, 0))
        self.assertEqual(grounding.parse_vi_number("4.09"), (4.09, 2))

    def test_extract_skips_codes_and_small_ints(self):
        nums = [raw for raw, _, _ in grounding.extract_numbers("Q01: top 5 bang, 99.441 đơn, SP3, 6,77%.")]
        self.assertEqual(nums, ["99.441", "6,77"])


class Grounding(unittest.TestCase):
    def test_numbers_from_sources_pass(self):
        text = "Có 99.441 đơn, tỷ lệ trễ 6,77%, điểm 4,09; tháng 2018-03 trễ 21,36% so với 14,31% tháng 2017-11."
        self.assertEqual(grounding.unverified_numbers(text, FACTS["tables"]), [])

    def test_rounding_allowed(self):
        self.assertEqual(grounding.unverified_numbers("tỷ lệ trễ khoảng 6,8%", FACTS["tables"]), [])

    def test_invented_number_flagged(self):
        self.assertEqual(grounding.unverified_numbers("điểm chênh 2,58 điểm, 120.000 đơn", FACTS["tables"]),
                         ["2,58", "120.000"])

    def test_unknown_source_reported(self):
        by_id = {t["id"]: t for t in FACTS["tables"]}
        check = grounding.check_item("99.441 đơn", ["Q01", "Q99"], by_id)
        self.assertEqual(check["unknown_sources"], ["Q99"])
        self.assertEqual(check["unverified"], [])


class SqlGuard(unittest.TestCase):
    def test_allows_select_on_dwh(self):
        sql = ("WITH x AS (SELECT order_id FROM dwh.fact_order_item) "
               "SELECT TOP (10) g.state_code, COUNT(*) AS so_don FROM dwh.fact_order_experience f "
               "JOIN dwh.dim_geography g ON g.geography_key = f.customer_geography_key "
               "JOIN x ON x.order_id = f.order_id WHERE g.state_code = N'SP;' GROUP BY g.state_code;")
        self.assertTrue(sql_guard.check(sql).startswith("WITH"))

    def test_rejects_dangerous(self):
        for sql in ["DELETE FROM dwh.fact_order_item",
                    "SELECT 1; DROP TABLE dwh.dim_date",
                    "SELECT * FROM audit.etl_run",
                    "SELECT * FROM sys.objects",
                    "SELECT * INTO dwh.x FROM dwh.dim_date",
                    "SELECT * FROM dwh.dim_date -- x",
                    "EXEC sp_who",
                    "SELECT * FROM OPENROWSET(BULK 'c:\\x', SINGLE_CLOB) a"]:
            with self.assertRaises(sql_guard.UnsafeSQL, msg=sql):
                sql_guard.check(sql)


class Schemas(unittest.TestCase):
    def _strict(self, node):
        if node.get("type") == "object":
            self.assertIs(node.get("additionalProperties"), False)
            self.assertEqual(set(node["required"]), set(node["properties"]))
            for child in node["properties"].values():
                self._strict(child)
        if node.get("type") == "array":
            self._strict(node["items"])

    def test_all_schemas_strict(self):
        for schema in (insight.SCHEMA, ask.SQL_SCHEMA, ask.ANSWER_SCHEMA):
            self._strict(schema)


FAKE_RESULT = {
    "tom_tat": [{"noi_dung": "Kho có 99.441 đơn, tỷ lệ trễ 6,77%.", "nguon": ["Q01"]}],
    "giai_thich": [{"van_de": "Đơn trễ bị đánh giá thấp", "bang_chung": "4,29 điểm so với 1,71 điểm",
                    "giai_thich": "Giả thuyết: trễ lâu làm khách không hài lòng; chênh 2,58 điểm.",
                    "muc_do_chac_chan": "trung_binh", "nguon": ["Q05"]}],
    "han_che": ["Không có dữ liệu về lý do trễ."],
}


class InsightFlow(unittest.TestCase):
    def test_end_to_end_with_mocked_llm(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump(FACTS, f, ensure_ascii=False)
        with mock.patch("ai.llm.call_json", return_value=json.loads(json.dumps(FAKE_RESULT))) as call, \
                redirect_stdout(io.StringIO()) as out:
            self.assertEqual(insight.main(["--facts-in", f.name]), 0)
        system, prompt, schema = call.call_args[0][:3]
        self.assertIn("Q05", prompt)
        self.assertIs(schema, insight.SCHEMA)
        md = out.getvalue()
        self.assertIn("99.441 đơn", md)
        self.assertIn("⚠ số không có trong dữ liệu: 2,58", md)   # số AI tự tính bị đánh dấu
        self.assertNotIn("⚠", md.split("## Giải thích")[0])       # phần tóm tắt khớp hết

    def test_dry_run_does_not_call_api(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump(FACTS, f, ensure_ascii=False)
        with mock.patch("ai.llm.call_json") as call, redirect_stdout(io.StringIO()):
            self.assertEqual(insight.main(["--facts-in", f.name, "--dry-run"]), 0)
        call.assert_not_called()


class AskFlow(unittest.TestCase):
    def test_answer_runs_guarded_sql_and_checks_numbers(self):
        plan = {"co_the_tra_loi": True, "ly_do": "",
                "sql": "SELECT TOP (1) g.state_code AS bang, 21.36 AS ty_le_tre_pct FROM dwh.dim_geography g"}
        reply = {"tra_loi": "Bang AL có tỷ lệ trễ cao nhất: 21,36%.", "luu_y": ""}
        result = {"columns": ["bang", "ty_le_tre_pct"], "rows": [["AL", 21.36]], "truncated": False}
        with mock.patch("ai.llm.call_json", side_effect=[plan, reply]), \
                mock.patch("ai.db.query", return_value=result) as q:
            res = ask.answer("Bang nào trễ nhiều nhất?", conn=object())
        self.assertEqual(q.call_args[0][1], plan["sql"])
        self.assertEqual(res["kiem_chung"]["unverified"], [])

    def test_unsafe_sql_never_reaches_db(self):
        plan = {"co_the_tra_loi": True, "ly_do": "", "sql": "DELETE FROM dwh.fact_order_item"}
        with mock.patch("ai.llm.call_json", return_value=plan), mock.patch("ai.db.query") as q:
            with self.assertRaises(sql_guard.UnsafeSQL):
                ask.answer("xoá hết", conn=object())
        q.assert_not_called()

    def test_unanswerable_question(self):
        plan = {"co_the_tra_loi": False, "ly_do": "Kho không có dữ liệu thời tiết.", "sql": ""}
        with mock.patch("ai.llm.call_json", return_value=plan), mock.patch("ai.db.query") as q:
            res = ask.answer("Trời mưa có làm giao trễ không?", conn=object())
        self.assertEqual(res["tra_loi"], plan["ly_do"])
        q.assert_not_called()


if __name__ == "__main__":
    unittest.main()
