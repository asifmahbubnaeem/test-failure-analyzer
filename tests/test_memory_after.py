import json
import unittest
from pathlib import Path

from tfa import agent
from tfa.case import load
from tfa.history import Record
from tfa.retrieve import Match
from tfa.signature import extract
from tfa.tools import Tools

from tests.test_agent import FINAL, ScriptedModel, call

V2 = Path(__file__).parent / "fixtures" / "cases_v2"
CASE = V2 / "case-0101"  # a test bug; FINAL answers test_bug


class FakeMemory:
    """Always returns one past failure resolved as `category`."""
    threshold = 0.6

    def __init__(self, category, score=0.93):
        rec = Record("hist-x", extract(load(CASE)), category, "the shop's sort is broken", "some-scenario")
        self.match = Match(score, rec)

    def similar(self, sig):
        return [self.match]

    def search(self, sig):
        return [self.match]


def answer(category):
    return json.dumps({"category": category, "confidence": 0.8, "root_cause": f"because {category}",
                       "evidence": ["from this run"]})


class MemoryAfterTests(unittest.TestCase):
    def test_memory_is_hidden_while_investigating(self):
        model = ScriptedModel([call("finish")], FINAL, root="test_bug")
        agent.investigate(load(CASE), model, memory=FakeMemory("test_bug"))
        first = model.requests[0]
        self.assertNotIn("Similar past failures", first["messages"][1]["content"])
        self.assertNotIn("search_history", {t["function"]["name"] for t in first["tools"]})
        self.assertNotIn("not answers to copy", json.dumps(model.requests))

    def test_agreement_confirms_without_another_turn(self):
        model = ScriptedModel([call("finish")], FINAL, root="test_bug")
        verdict, usage = agent.investigate(load(CASE), model, memory=FakeMemory("test_bug"))
        self.assertEqual((verdict.category, usage["memory_agrees"], usage["needs_review"]), ("test_bug", True, False))
        self.assertEqual(usage["memory_shown"], [["hist-x", 0.93]])
        self.assertNotIn("memory_reconciled", usage)
        self.assertEqual(len(model.requests), 2)  # the loop step and the final answer, nothing more

    def test_with_reconcile_on_a_disagreement_gets_one_turn_and_a_review_flag(self):
        model = ScriptedModel([call("finish")], FINAL, answer("test_bug"), root="test_bug")
        verdict, usage = agent.investigate(load(CASE), model, memory=FakeMemory("product_bug"), memory_reconcile=True)
        reconcile = model.requests[-1]["messages"][-1]["content"]
        self.assertIn("resolved as product_bug: the shop's sort is broken", reconcile)
        self.assertIn("Your verdict says test_bug", reconcile)
        self.assertEqual(verdict.category, "test_bug")
        self.assertEqual(usage["memory_reconciled"], {"own": "test_bug", "past": "product_bug", "final": "test_bug"})
        self.assertTrue(usage["needs_review"])

    def test_with_reconcile_on_the_agent_may_change_its_mind(self):
        model = ScriptedModel([call("finish")], FINAL, answer("product_bug"), root="product_bug")
        verdict, usage = agent.investigate(load(CASE), model, memory=FakeMemory("product_bug"), memory_reconcile=True)
        self.assertEqual((verdict.category, usage["memory_reconciled"]["final"]), ("product_bug", "product_bug"))
        self.assertTrue(usage["needs_review"])

    def test_no_match_means_nothing_happens(self):
        class Empty(FakeMemory):
            def similar(self, sig):
                return []
        model = ScriptedModel([call("finish")], FINAL, root="test_bug")
        verdict, usage = agent.investigate(load(CASE), model, memory=Empty("x"))
        self.assertEqual((usage["memory_shown"], usage.get("memory_agrees")), ([], None))
        self.assertFalse(usage["needs_review"])

    def test_no_verify_nudge_in_this_mode(self):
        # The agent never saw a match while investigating, so there was nothing to copy.
        model = ScriptedModel([call("finish")], FINAL, root="test_bug")
        _, usage = agent.investigate(load(CASE), model, memory=FakeMemory("test_bug"))
        self.assertFalse(usage["verify_nudged"])
        self.assertEqual(Tools.MEMORY_TOOLS, {"search_history"})

    def test_by_default_a_disagreement_keeps_the_own_verdict_and_flags_it(self):
        model = ScriptedModel([call("finish")], FINAL, root="test_bug")
        verdict, usage = agent.investigate(load(CASE), model, memory=FakeMemory("product_bug"))
        self.assertEqual(verdict.category, "test_bug")
        self.assertEqual(usage["memory_conflict"], {"own": "test_bug", "past": "product_bug"})
        self.assertNotIn("memory_reconciled", usage)
        self.assertTrue(usage["needs_review"])
        self.assertEqual(len(model.requests), 2)  # no extra turn
        self.assertNotIn("Past resolutions are sometimes wrong", json.dumps(model.requests))
