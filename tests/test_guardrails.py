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
