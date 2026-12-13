"""Kiểm thử không cần SQL Server và không gọi API (Gemini và cơ sở dữ liệu được giả lập).
Chạy từ thư mục gốc repo:  python -m unittest discover -s ai/tests -t .
Số liệu trong FACTS chỉ để kiểm thử, không phải kết quả thật của kho."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from ai import ask, db, facts, grounding, insight, llm, sql_guard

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


ANSWERS = [{"ma": code, "tra_loi": "Có 99.441 đơn." if code == "BQ01" else "Tỷ lệ trễ 6,77%.", "nguon": ["Q01"]}
           for code in facts.BUSINESS_QUESTIONS]

FAKE_RESULT = {
    "tom_tat": [{"noi_dung": "Kho có 99.441 đơn, tỷ lệ trễ 6,77%.", "nguon": ["Q01"]}],
    "tra_loi_cau_hoi": ANSWERS,
    "giai_thich": [{"van_de": "Đơn trễ bị đánh giá thấp", "bang_chung": "4,29 điểm so với 1,71 điểm",
                    "giai_thich": "Giả thuyết: trễ lâu làm khách không hài lòng; chênh 2,58 điểm.",
                    "lap_luan": ["So điểm ON_TIME với LATE_GT7 trong Q05"],
                    "muc_do_chac_chan": "trung_binh", "nguon": ["Q05"]}],
    "han_che": ["Không có dữ liệu về lý do trễ."],
}

CLEAN_RESULT = json.loads(json.dumps(FAKE_RESULT))
CLEAN_RESULT["giai_thich"][0]["giai_thich"] = "Giả thuyết: trễ lâu làm khách không hài lòng."


def _facts_file():
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(FACTS, f, ensure_ascii=False)
    return f.name


class InsightFlow(unittest.TestCase):
    def test_end_to_end_with_mocked_llm(self):
        with mock.patch("ai.llm.call_json", side_effect=lambda *a, **k: json.loads(json.dumps(FAKE_RESULT))) as call, \
                redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()):
            self.assertEqual(insight.main(["--facts-in", _facts_file()]), 0)
        system, prompt, schema = call.call_args_list[0][0][:3]
        self.assertIn("Q05", prompt)
        self.assertIn("BQ10", prompt)                              # 10 câu hỏi nghiệp vụ có trong prompt
        self.assertIn("<vi_du>", system)                            # mặc định: one-shot + CoT
        self.assertIs(schema, insight.SCHEMA)
        self.assertEqual(call.call_count, 2)                        # có số sai -> tự sửa đúng 1 lần
        self.assertIn("<phan_hoi_kiem_chung>", call.call_args_list[1][0][1])
        self.assertIn("2,58", call.call_args_list[1][0][1])
        md = out.getvalue()
        self.assertIn("99.441 đơn", md)
        self.assertIn("| BQ10 |", md)
        self.assertIn("⚠ số không có trong dữ liệu: 2,58", md)   # AI không sửa được thì vẫn bị đánh dấu
        self.assertNotIn("⚠", md.split("## Giải thích")[0])       # tóm tắt và 10 câu trả lời khớp hết

    def test_clean_result_needs_one_call(self):
        with mock.patch("ai.llm.call_json", return_value=json.loads(json.dumps(CLEAN_RESULT))) as call, \
                redirect_stdout(io.StringIO()) as out:
            self.assertEqual(insight.main(["--facts-in", _facts_file()]), 0)
        self.assertEqual(call.call_count, 1)
        self.assertNotIn("⚠", out.getvalue())

    def test_repair_fixes_numbers(self):
        with mock.patch("ai.llm.call_json", side_effect=[json.loads(json.dumps(FAKE_RESULT)),
                                                         json.loads(json.dumps(CLEAN_RESULT))]), \
                redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()):
            self.assertEqual(insight.main(["--facts-in", _facts_file()]), 0)
        self.assertNotIn("⚠", out.getvalue())
        self.assertIn("số lần gọi: 2", out.getvalue())

    def test_zero_shot_and_focus(self):
        with mock.patch("ai.llm.call_json", return_value=json.loads(json.dumps(CLEAN_RESULT))) as call, \
                redirect_stdout(io.StringIO()):
            insight.main(["--facts-in", _facts_file(), "--prompt-style", "zero_shot", "--focus", "Trễ tháng 03/2018"])
        system, prompt = call.call_args[0][:2]
        self.assertNotIn("<vi_du>", system)
        self.assertNotIn("<quy_trinh_phan_tich>", system)
        self.assertIn("Trễ tháng 03/2018", prompt)

    def test_db_rows_include_business_questions(self):
        result = insight.verify(json.loads(json.dumps(CLEAN_RESULT)), FACTS)
        rows = insight.rows_for_db(result)
        cau_hoi = [r for r in rows if r[0] == "cau_hoi"]
        self.assertEqual([r[1] for r in cau_hoi], list(range(1, 11)))
        self.assertTrue(cau_hoi[0][2].startswith("BQ01. "))
        reasoning = [r[8] for r in rows if r[0] == "giai_thich"]
        self.assertEqual(reasoning, ["So điểm ON_TIME với LATE_GT7 trong Q05"])

    def test_dry_run_does_not_call_api(self):
        with mock.patch("ai.llm.call_json") as call, redirect_stdout(io.StringIO()):
            self.assertEqual(insight.main(["--facts-in", _facts_file(), "--dry-run"]), 0)
        call.assert_not_called()


class FactsCatalog(unittest.TestCase):
    def test_every_business_question_has_a_table(self):
        covered = {code for q in facts.QUERIES for code in q["bq"]}
        self.assertEqual(covered, set(facts.BUSINESS_QUESTIONS))

    def test_query_ids_unique(self):
        ids = [q["id"] for q in facts.QUERIES]
        self.assertEqual(len(ids), len(set(ids)))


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

    def test_sql_error_is_repaired_once(self):
        bad = {"co_the_tra_loi": True, "ly_do": "", "sql": "SELECT sai_cot FROM dwh.dim_date"}
        good = {"co_the_tra_loi": True, "ly_do": "", "sql": "SELECT TOP (1) calendar_year AS nam FROM dwh.dim_date"}
        reply = {"tra_loi": "Năm 2016.", "luu_y": ""}
        result = {"columns": ["nam"], "rows": [[2016]], "truncated": False}
        with mock.patch("ai.llm.call_json", side_effect=[bad, good, reply]) as call, \
                mock.patch("ai.db.query", side_effect=[db.SqlError("Invalid column name 'sai_cot'"), result]):
            res = ask.answer("Năm đầu tiên?", conn=object())
        self.assertEqual(res["sql"], good["sql"])
        self.assertIn("Invalid column name", call.call_args_list[1][0][1])   # lỗi được gửi lại cho AI

    def test_unanswerable_question(self):
        plan = {"co_the_tra_loi": False, "ly_do": "Kho không có dữ liệu thời tiết.", "sql": ""}
        with mock.patch("ai.llm.call_json", return_value=plan), mock.patch("ai.db.query") as q:
            res = ask.answer("Trời mưa có làm giao trễ không?", conn=object())
        self.assertEqual(res["tra_loi"], plan["ly_do"])
        q.assert_not_called()


class GeminiWrapper(unittest.TestCase):
    """llm.call_json với client Gemini giả: không cần mạng, không cần API key thật."""

    def _response(self, text, reason="STOP"):
        cand = mock.Mock(finish_reason=f"FinishReason.{reason}")
        usage = mock.Mock(prompt_token_count=10, candidates_token_count=5, thoughts_token_count=3)
        return mock.Mock(candidates=[cand], text=text, prompt_feedback=None, usage_metadata=usage)

    def _call(self, response):
        client = mock.Mock()
        client.models.generate_content.return_value = response
        with mock.patch("ai.llm._client", return_value=client), mock.patch("ai.llm._config", return_value="cfg"):
            return llm.call_json("sys", "user", {"type": "object"}), client

    def test_parses_json_and_records_usage(self):
        out, client = self._call(self._response('{"a": 1}'))
        self.assertEqual(out, {"a": 1})
        self.assertEqual(llm.last_usage, {"input": 10, "output": 5, "thinking": 3})
        self.assertEqual(client.models.generate_content.call_args.kwargs["contents"], "user")

    def test_max_tokens_and_safety_raise(self):
        with self.assertRaises(llm.AIError):
            self._call(self._response('{"a"', reason="MAX_TOKENS"))
        with self.assertRaises(llm.AIError):
            self._call(self._response("", reason="SAFETY"))

    def test_missing_key_message(self):
        with mock.patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(llm.AIError) as ctx:
                llm._client()
        self.assertIn("GEMINI_API_KEY", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
