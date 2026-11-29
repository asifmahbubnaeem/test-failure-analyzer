import json
import unittest
from dataclasses import replace
from pathlib import Path

from tfa import signature
from tfa.case import load

V2 = Path(__file__).parent / "fixtures" / "cases_v2"


class NormaliseTests(unittest.TestCase):
    def test_run_to_run_noise_is_removed(self):
        a = "playwright._impl._errors.TimeoutError: Page.click: Timeout 30000ms exceeded."
        b = "playwright._impl._errors.TimeoutError: Page.click: Timeout 10000ms exceeded."
        self.assertEqual(signature.normalise(a), signature.normalise(b))
        self.assertEqual(signature.normalise(a), "TimeoutError: Page.click: Timeout <n> exceeded.")

    def test_hosts_ports_and_addresses_are_masked(self):
        text = "Actual value: http://127.0.0.1:8000/ from <method object at 0x74fa2bc83190>"
        self.assertEqual(signature.normalise(text), "Actual value: <host>/ from <method object at <addr>>")

    def test_only_the_first_line_is_kept_and_capped(self):
        self.assertEqual(signature.normalise("first\nsecond"), "first")
        self.assertLessEqual(len(signature.normalise("x" * 500)), signature.MESSAGE_CAP)

    def test_words_that_matter_survive(self):
        text = "AssertionError: assert 'ORDER PLACED' in 'THANK YOU FOR YOUR ORDER!'"
        self.assertEqual(signature.normalise(text), text)

    def test_locators_are_pulled_out_of_call_logs(self):
        log = "Call log:\n  - waiting for locator(\"[data-test='error']\") to be visible\n  - waiting for locator(\"#menu-button\")"
        self.assertEqual(signature.locators(log), ["[data-test='error']", "#menu-button"])

    def test_short_test_names(self):
        self.assertEqual(signature.short_test("tests.test_suites.test_cart::test_x[chromium]"), "test_cart::test_x")


class ExtractTests(unittest.TestCase):
    def test_same_case_same_signature(self):
        self.assertEqual(signature.extract(load(V2 / "case-0103")), signature.extract(load(V2 / "case-0103")))

    def test_rerun_states(self):
        self.assertEqual(signature.extract(load(V2 / "case-0102")).rerun, "some passed")
        self.assertEqual(signature.extract(load(V2 / "case-0103")).rerun, "all failed again")
        self.assertEqual(signature.extract(replace(load(V2 / "case-0102"), rerun=None)).rerun, "unknown")

    def test_server_side_symptoms_use_shares_not_counts(self):
        flaky = signature.extract(load(V2 / "case-0102"))
        down = signature.extract(load(V2 / "case-0103"))
        self.assertEqual(flaky.server_errors, ["POST /api/cart/{item}: some calls failed"])
        self.assertEqual(down.server_errors, ["GET /inventory.html: all calls failed"])
        self.assertTrue(any(e.startswith("OperationalError: connection failed") for e in down.app_exceptions))
        self.assertNotIn("5999", " ".join(down.app_exceptions))

    def test_files_and_tests(self):
        sig = signature.extract(load(V2 / "case-0101"))
        self.assertEqual(sig.tests, ["test_catalog::test_sort_by_name_za"])
        self.assertIn("suite/tests/test_suites/test_catalog.py", sig.files)

    def test_signature_never_carries_the_answer(self):
        for case_id in ("case-0026", "case-0101", "case-0102", "case-0103"):
            label = json.loads((V2 / case_id / "label.json").read_text())
            text = signature.extract(load(V2 / case_id)).as_text()
            for secret in (label["category"], label["scenario"], label["root_cause"], label["noise_patch"]):
                self.assertNotIn(secret, text, case_id)

    def test_long_test_lists_are_shortened_in_text(self):
        text = signature.extract(load(V2 / "case-0103")).as_text()
        self.assertIn("Failing tests (14)", text)
        self.assertIn("and 6 more", text)
