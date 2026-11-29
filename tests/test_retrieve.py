import unittest
from pathlib import Path

from tfa import history
from tfa.case import load
from tfa.retrieve import KeywordRetriever, features, similarity
from tfa.signature import Signature, extract

V2 = Path(__file__).parent / "fixtures" / "cases_v2"


class SimilarityTests(unittest.TestCase):
    def test_identical_is_one(self):
        f = features(extract(load(V2 / "case-0103")))
        self.assertAlmostEqual(similarity(f, f), 1.0)

    def test_parts_empty_on_both_sides_are_skipped(self):
        a = features(Signature(tests=["t::a"], rerun="all failed again"))
        self.assertAlmostEqual(similarity(a, a), 1.0)

    def test_a_part_present_on_one_side_only_pulls_apart(self):
        base = Signature(tests=["t::a"], rerun="all failed again")
        with_errors = Signature(tests=["t::a"], rerun="all failed again", server_errors=["GET /x: all calls failed"])
        self.assertLess(similarity(features(base), features(with_errors)), 1.0)

    def test_a_long_test_list_does_not_drown_other_parts(self):
        many = [f"t::case_{i}" for i in range(15)]
        typo = Signature(tests=many, errors=["TimeoutError: Page.click: Timeout <n> exceeded."])
        outage = Signature(tests=many, errors=["TimeoutError: Page.click: Timeout <n> exceeded."],
                           server_errors=["GET /inventory.html: all calls failed"],
                           app_exceptions=["OperationalError: connection failed"])
        self.assertLess(similarity(features(typo), features(outage)), 0.6)


class RetrieverTests(unittest.TestCase):
    def setUp(self):
        self.records = history.build(V2)  # fixtures carry labels, so they can stand in for history

    def test_a_case_finds_itself_first(self):
        found = KeywordRetriever(self.records).search(extract(load(V2 / "case-0102")), k=2)
        self.assertEqual(found[0].record.record_id, "case-0102")
        self.assertGreater(found[0].score, found[1].score)

    def test_excluding_a_scenario_removes_it(self):
        scenario = next(r.scenario for r in self.records if r.record_id == "case-0102")
        found = KeywordRetriever(self.records).search(extract(load(V2 / "case-0102")), k=10, exclude_scenario=scenario)
        self.assertNotIn(scenario, {m.record.scenario for m in found})

    def test_resolution_text(self):
        r = next(r for r in self.records if r.record_id == "case-0026")
        self.assertTrue(r.resolution().startswith("product_bug: "))
