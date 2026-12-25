import json
import unittest
from pathlib import Path

from tfa import agent, guardrails
from tfa.case import load
from tfa.llm import Reply
from tfa.tools import Tools

V2 = Path(__file__).parent / "fixtures" / "cases_v2"
FINAL = json.dumps({"category": "test_bug", "confidence": 0.8, "root_cause": "asserts ascending", "evidence": ["x"]})


def call(name, **args):
    return {"function": {"name": name, "arguments": args}}


class ScriptedModel:
    """Plays back tool calls, then plain text, then the final JSON; records every request.
    The root-cause check (a separate call after the verdict) is answered with `root`, a category
    or None, and recorded apart in root_requests so the scripted turns stay as they were."""

    def __init__(self, *turns, root=None):
        self.turns = list(turns)
        self.requests = []
        self.root, self.root_requests = root, []

    def chat(self, messages, json_schema=None, think=False, tools=None):
        if json_schema is guardrails.ROOT_SCHEMA:
            self.root_requests.append(messages)
            return Reply(content=json.dumps({"category": self.root}), seconds=1, prompt_tokens=20, output_tokens=3)
        self.requests.append({"messages": [dict(m) for m in messages], "tools": tools, "schema": json_schema})
        turn = self.turns.pop(0)
        if isinstance(turn, list):
            return Reply(content="", seconds=1, prompt_tokens=50, output_tokens=5, tool_calls=turn)
        return Reply(content=turn, seconds=1, prompt_tokens=50, output_tokens=5)


class AgentTests(unittest.TestCase):
    def test_runs_tools_feeds_results_back_and_returns_verdict(self):
        case = load(V2 / "case-0101")
        test = case.report.failures[0].test
        model = ScriptedModel([call("get_rerun_result")], [call("get_test_source", test=test)], [call("finish")], FINAL)
        trace = []
        verdict, usage = agent.investigate(case, model, trace)
        self.assertEqual((verdict.category, usage["tool_calls"], usage["steps"]), ("test_bug", 2, 3))
        self.assertEqual((usage["model_category"], usage["guardrails"]), ("test_bug", []))
        tool_msgs = [m for m in model.requests[2]["messages"] if m["role"] == "tool"]
        self.assertIn("failed again", tool_msgs[0]["content"])
        self.assertIn("assert_sorted(names)", tool_msgs[1]["content"])
        self.assertIsNotNone(model.requests[-1]["schema"])  # the last call asks for the verdict schema
        self.assertEqual([t["kind"] for t in trace].count("tool"), 2)

    def test_guardrail_overrides_and_keeps_the_model_answer(self):
        model = ScriptedModel([call("finish")], FINAL)
        verdict, usage = agent.investigate(load(V2 / "case-0102"), model)
        self.assertEqual((verdict.category, usage["model_category"], usage["guardrails"]),
                         ("flaky", "test_bug", ["rerun-passed"]))
        verdict, usage = agent.investigate(load(V2 / "case-0102"), ScriptedModel([call("finish")], FINAL), guard=False)
        self.assertEqual(verdict.category, "test_bug")

    def test_label_never_reaches_the_model(self):
        case = load(V2 / "case-0026")
        model = ScriptedModel([call("get_diff"), call("get_app_log_summary")], [call("finish")], FINAL)
        agent.investigate(case, model)
        sent = json.dumps([r["messages"] for r in model.requests])
        label = json.loads((V2 / "case-0026" / "label.json").read_text())
        for secret in (label["scenario"], label["root_cause"], label["noise_patch"], label["case_id"]):
            self.assertNotIn(secret, sent)

    def test_step_limit_stops_a_model_that_never_stops(self):
        model = ScriptedModel(*([[call("list_changed_files")]] * agent.MAX_STEPS), FINAL)
        _, usage = agent.investigate(load(V2 / "case-0101"), model)
        self.assertEqual(usage["steps"], agent.MAX_STEPS)

    def test_unknown_tool_and_string_arguments_do_not_crash(self):
        bad = [{"function": {"name": "rm_rf", "arguments": {}}},
               {"function": {"name": "get_diff", "arguments": '{"path": "docker-compose.yml"}'}}]
        model = ScriptedModel(bad, [call("finish")], FINAL)
        agent.investigate(load(V2 / "case-0103"), model)
        tool_msgs = [m["content"] for m in model.requests[1]["messages"] if m["role"] == "tool"]
        self.assertTrue(tool_msgs[0].startswith("error: no tool"))
        self.assertIn("docker-compose.yml", tool_msgs[1])


    def test_overview_carries_the_cheap_facts(self):
        text = agent.overview(load(V2 / "case-0102"))
        for part in ("passed on rerun", "Files changed in this run", "POST /api/cart/{item}: 12 of"):
            self.assertIn(part, text)

    def test_a_reply_without_a_tool_call_gets_nudged_not_ended(self):
        model = ScriptedModel("Next, I will check the test code.", [call("get_diff")], [call("finish")], FINAL)
        trace = []
        _, usage = agent.investigate(load(V2 / "case-0101"), model, trace)
        self.assertEqual((usage["nudges"], usage["tool_calls"]), (1, 1))
        self.assertIn("nudge", [t["kind"] for t in trace])

    def test_nudges_are_limited(self):
        model = ScriptedModel(*(["thinking out loud"] * (agent.MAX_NUDGES + 1)), FINAL)
        _, usage = agent.investigate(load(V2 / "case-0101"), model)
        self.assertEqual(usage["nudges"], agent.MAX_NUDGES)


    def test_repeating_a_failed_call_is_refused(self):
        bad = [call("read_source", path="nope.py")]
        model = ScriptedModel(bad, bad, [call("finish")], FINAL)
        agent.investigate(load(V2 / "case-0101"), model)
        tool_msgs = [m["content"] for m in model.requests[-1]["messages"] if m["role"] == "tool"]
        self.assertIn("already made this exact call", tool_msgs[1])

    def test_overview_includes_diff_and_failing_test_source(self):
        text = agent.overview(load(V2 / "case-0101"))
        self.assertIn("assert_sorted(names)", text)
        self.assertIn("diff --git", text)


class ToolTests(unittest.TestCase):
    def test_test_source_accepts_short_names(self):
        t = Tools(load(V2 / "case-0101"))
        for name in ("test_sort_by_name_za", "test_sort_by_name_za[chromium]",
                     "tests.test_suites.test_catalog::test_sort_by_name_za[chromium]", "test_cart_persists_across_navigation"):
            self.assertIn("def test_", t.call("get_test_source", {"test": name}), name)
        self.assertTrue(t.call("get_test_source", {"test": "no_such_test"}).startswith("error"))

    def test_extra_arguments_are_ignored(self):
        t = Tools(load(V2 / "case-0102"))
        self.assertTrue(t.call("get_rerun_result", {"test": "x", "test_name": "y"}).startswith("2 of 4"))

    def test_rerun_distinguishes_flaky_from_consistent(self):
        self.assertIn("passed on rerun", Tools(load(V2 / "case-0102")).call("get_rerun_result", {}))
        self.assertTrue(Tools(load(V2 / "case-0026")).call("get_rerun_result", {}).startswith("1 of 1"))

    def test_source_cannot_escape_the_snapshot(self):
        out = Tools(load(V2 / "case-0101")).call("read_source", {"path": "../../../etc/passwd"})
        self.assertTrue(out.startswith("error"))

    def test_diff_paths_work_with_or_without_suite_prefix(self):
        t = Tools(load(V2 / "case-0101"))
        self.assertIn("def test_sort_by_name_za", t.call("read_source", {"path": "suite/tests/test_suites/test_catalog.py"}))

    def test_results_are_capped(self):
        out = Tools(load(V2 / "case-0026")).call("read_source", {"path": "shop/app.py"})
        self.assertLessEqual(len(out), 2600)

    def test_v1_cases_still_load(self):
        c = load(Path(__file__).parent / "fixtures" / "cases" / "case-0001")
        self.assertIsNone(c.rerun)
        self.assertEqual(Tools(c).call("get_rerun_result", {}), "No rerun was recorded for this run.")


if __name__ == "__main__":
    unittest.main()

    def test_root_cause_disagreement_flags_but_keeps_the_verdict(self):
        model = ScriptedModel([call("finish")], FINAL, root="product_bug")
        verdict, usage = agent.investigate(load(V2 / "case-0101"), model)
        self.assertEqual((verdict.category, usage["needs_review"], usage["root_cause_category"]),
                         ("test_bug", True, "product_bug"))
        self.assertEqual(len(model.root_requests), 1)
        agreeing = ScriptedModel([call("finish")], FINAL, root="test_bug")
        self.assertFalse(agent.investigate(load(V2 / "case-0101"), agreeing)[1]["needs_review"])

    def test_the_check_reads_the_verdict_after_the_rerun_rule(self):
        # Flaky run: the rerun rule makes it flaky, and flaky vs product_bug is not flagged.
        model = ScriptedModel([call("finish")], FINAL, root="product_bug")
        verdict, usage = agent.investigate(load(V2 / "case-0102"), model)
        self.assertEqual((verdict.category, usage["guardrails"], usage["needs_review"]),
                         ("flaky", ["rerun-passed"], False))

    def test_no_guardrails_means_no_root_check(self):
        model = ScriptedModel([call("finish")], FINAL, root="product_bug")
        verdict, usage = agent.investigate(load(V2 / "case-0101"), model, guard=False)
        self.assertEqual((verdict.category, model.root_requests), ("test_bug", []))


class SourcePathTests(unittest.TestCase):
    """read_source must work on any repository layout, not just the lab's."""

    def test_a_path_is_found_however_much_of_it_is_given(self):
        t = Tools(load(V2 / "case-0026"))
        for p in ("tests/test_suites/test_catalog.py", "repo/suite/tests/test_suites/test_catalog.py", "test_catalog.py"):
            self.assertIn("from playwright", t.call("read_source", {"path": p}), p)

    def test_a_missing_file_names_what_the_snapshot_has(self):
        out = Tools(load(V2 / "case-0026")).call("read_source", {"path": "src/nothing.py"})
        self.assertIn("the snapshot has: shop/, tests/", out)
