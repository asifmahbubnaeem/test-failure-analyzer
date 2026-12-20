import unittest
from dataclasses import replace
from pathlib import Path

from tfa import guardrails
from tfa.case import load
from tfa.parsers import junit
from tfa.schema import Verdict

V2 = Path(__file__).parent / "fixtures" / "cases_v2"
ENV = Verdict(category="environment", confidence=0.9, root_cause="cart API returns 500", evidence=["a", "b", "c"])


class GuardrailTests(unittest.TestCase):
    def test_a_test_passing_on_rerun_makes_it_flaky(self):
        verdict, fired = guardrails.apply(load(V2 / "case-0102"), ENV)
        self.assertEqual((verdict.category, fired), ("flaky", ["rerun-passed"]))
        self.assertEqual(verdict.root_cause, ENV.root_cause)
        self.assertIn("2 of 4 failed tests passed", verdict.evidence[0])
        self.assertEqual(len(verdict.evidence), 3)

    def test_consistent_failures_are_left_alone(self):
        for case_id, category in (("case-0101", "test_bug"), ("case-0103", "environment"), ("case-0026", "product_bug")):
            v = replace(ENV, category=category)
            self.assertEqual(guardrails.apply(load(V2 / case_id), v), (v, []), case_id)

    def test_already_flaky_is_unchanged(self):
        v = replace(ENV, category="flaky")
        self.assertEqual(guardrails.apply(load(V2 / "case-0102"), v), (v, []))

    def test_missing_or_incomplete_rerun_is_not_trusted(self):
        case = load(V2 / "case-0102")
        self.assertEqual(guardrails.apply(replace(case, rerun=None), ENV), (ENV, []))
        self.assertEqual(guardrails.apply(replace(case, rerun=junit.Report(tests=1)), ENV), (ENV, []))


class RootCauseTests(unittest.TestCase):
    TB = Verdict(category="test_bug", confidence=0.9, root_cause="the app checks for None, so no error shows",
                 evidence=["a", "b", "c"])

    def test_product_vs_test_disagreement_is_flagged(self):
        self.assertTrue(guardrails.needs_review(self.TB, "product_bug"))

    def test_agreement_or_other_categories_are_not_flagged(self):
        for cat in ("test_bug", "environment", "flaky", None):
            self.assertFalse(guardrails.needs_review(self.TB, cat), cat)
        self.assertFalse(guardrails.needs_review(replace(self.TB, category="flaky"), "environment"))

    def test_the_question_carries_only_the_root_cause(self):
        class Fake:
            def chat(self, messages, json_schema=None, **_):
                self.messages, self.schema = messages, json_schema
                from tfa.llm import Reply
                return Reply(content='{"category": "product_bug"}', seconds=1, prompt_tokens=1, output_tokens=1)
        fake = Fake()
        category, _ = guardrails.root_cause_category(self.TB, fake)
        self.assertEqual(category, "product_bug")
        self.assertIn(self.TB.root_cause, fake.messages[0]["content"])
        self.assertNotIn("test_bug", fake.messages[0]["content"].split("root cause was found")[1])
        self.assertIs(fake.schema, guardrails.ROOT_SCHEMA)

    def test_bad_reply_means_no_flag(self):
        class Bad:
            def chat(self, *a, **k):
                from tfa.llm import Reply
                return Reply(content="not json", seconds=1, prompt_tokens=1, output_tokens=1)
        category, _ = guardrails.root_cause_category(self.TB, Bad())
        self.assertIsNone(category)
        self.assertFalse(guardrails.needs_review(self.TB, category))


class SideConflictTests(unittest.TestCase):
    def test_blaming_the_test_when_only_app_code_changed_is_flagged(self):
        from tfa.signature import Signature
        v = Verdict(category="test_bug", confidence=0.9, root_cause="the test reads the price text", evidence=["a"])
        self.assertEqual(guardrails.side_conflict(v, Signature(related_files=["shop/static/shop.js"])), "app")

    def test_blaming_the_app_when_only_test_code_changed_is_flagged(self):
        from tfa.signature import Signature
        v = Verdict(category="product_bug", confidence=0.9, root_cause="sorting is wrong", evidence=["a"])
        self.assertEqual(guardrails.side_conflict(v, Signature(related_files=["suite/tests/test_suites/test_catalog.py"])), "test")

    def test_no_flag_when_sides_agree_unknown_or_mixed_or_other_category(self):
        from tfa.signature import Signature
        tb = Verdict(category="test_bug", confidence=0.9, root_cause="x", evidence=["a"])
        env = Verdict(category="environment", confidence=0.9, root_cause="x", evidence=["a"])
        self.assertIsNone(guardrails.side_conflict(tb, Signature(related_files=["suite/tests/pages/cart_page.py"])))
        self.assertIsNone(guardrails.side_conflict(tb, Signature()))
        self.assertIsNone(guardrails.side_conflict(tb, Signature(related_files=["shop/app.py", "suite/tests/test_x.py"])))
        self.assertIsNone(guardrails.side_conflict(env, Signature(related_files=["shop/app.py"])))
