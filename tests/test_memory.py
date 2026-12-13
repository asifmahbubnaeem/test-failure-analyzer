import json
import unittest
from pathlib import Path

from tfa import agent, history
from tfa import memory as mem
from tfa.case import load
from tfa.retrieve import KeywordRetriever
from tfa.signature import extract
from tfa.tools import Tools

from tests.test_agent import FINAL, ScriptedModel, call

V2 = Path(__file__).parent / "fixtures" / "cases_v2"


def label(case_id):
    return json.loads((V2 / case_id / "label.json").read_text())


class MemoryTests(unittest.TestCase):
    def setUp(self):
        # The fixtures carry labels, so they stand in for a history of resolved failures.
        self.memory = mem.Memory(KeywordRetriever(history.build(V2)))

    def test_recurring_shows_the_match_with_what_it_shares(self):
        case = load(V2 / "case-0101")
        text = agent.overview(case, self.memory)
        self.assertIn("Similar past failures", text)
        self.assertIn(label("case-0101")["root_cause"], text)
        self.assertIn("failing tests: test_catalog::test_sort_by_name_za", text)

    def test_below_the_cut_off_nothing_is_shown(self):
        strict = mem.Memory(self.memory.retriever, threshold=1.01)
        self.assertIn("No similar past failure on record.", agent.overview(load(V2 / "case-0101"), strict))

    def test_new_failure_mode_never_reveals_the_own_resolution(self):
        for case_id in ("case-0026", "case-0101", "case-0102", "case-0103"):
            lab = label(case_id)
            m = self.memory.excluding(lab["scenario"])
            model = ScriptedModel([call("search_history")], [call("finish")], FINAL)
            agent.investigate(load(V2 / case_id), model, memory=m, memory_first=True)
            sent = json.dumps([r["messages"] for r in model.requests])
            self.assertNotIn(lab["root_cause"], sent, case_id)
            self.assertNotIn(lab["scenario"], sent, case_id)

    def test_memory_tool_and_rule_only_with_memory(self):
        names = lambda schemas: {s["function"]["name"] for s in schemas}  # noqa: E731
        self.assertNotIn("search_history", names(Tools.schemas()))
        self.assertIn("search_history", names(Tools.schemas(with_memory=True)))
        without = ScriptedModel([call("finish")], FINAL)
        agent.investigate(load(V2 / "case-0101"), without)
        self.assertNotIn("Similar past failures", json.dumps(without.requests))
        with_mem = ScriptedModel([call("finish")], [call("finish")], FINAL)  # first finish is refused
        _, usage = agent.investigate(load(V2 / "case-0101"), with_mem, memory=self.memory, memory_first=True)
        self.assertIn("not answers to copy", with_mem.requests[-1]["messages"][-1]["content"])
        self.assertEqual(usage["memory_shown"][0][0], "case-0101")

    def test_search_history_tool(self):
        t = Tools(load(V2 / "case-0102"), self.memory)
        out = t.call("search_history", {})
        self.assertIn("similarity", out)
        self.assertIn("resolved as", out)
        self.assertIn("No history", Tools(load(V2 / "case-0102")).call("search_history", {}))

    def test_shared_parts_are_named(self):
        sig = extract(load(V2 / "case-0103"))
        match = self.memory.similar(sig)[0]
        self.assertIn("server errors: GET /inventory.html: all calls failed", mem.shared(sig, match))

    def test_finishing_unchecked_after_a_match_is_refused_once(self):
        model = ScriptedModel([call("finish")], [call("get_rerun_result")], [call("finish")], FINAL)
        trace = []
        _, usage = agent.investigate(load(V2 / "case-0101"), model, trace, memory=self.memory, memory_first=True)
        self.assertTrue(usage["verify_nudged"])
        self.assertEqual(usage["tool_calls"], 1)
        refusal = [m for m in model.requests[1]["messages"] if m["role"] == "tool"]
        self.assertIn("Not yet", refusal[-1]["content"])
        self.assertIn("verify_nudge", [t["kind"] for t in trace])

    def test_refused_only_once(self):
        model = ScriptedModel([call("finish")], [call("finish")], FINAL)
        _, usage = agent.investigate(load(V2 / "case-0101"), model, memory=self.memory, memory_first=True)
        self.assertEqual((usage["verify_nudged"], usage["tool_calls"]), (True, 0))

    def test_no_refusal_without_a_match_or_after_checking(self):
        strict = mem.Memory(self.memory.retriever, threshold=1.01)  # nothing shown
        _, usage = agent.investigate(load(V2 / "case-0101"), ScriptedModel([call("finish")], FINAL), memory=strict, memory_first=True)
        self.assertFalse(usage["verify_nudged"])
        checked = ScriptedModel([call("get_rerun_result")], [call("finish")], FINAL)
        _, usage = agent.investigate(load(V2 / "case-0101"), checked, memory=self.memory, memory_first=True)
        self.assertFalse(usage["verify_nudged"])
