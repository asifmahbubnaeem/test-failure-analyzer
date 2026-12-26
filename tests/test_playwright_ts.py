"""A Playwright Test (TypeScript) failure shaped like the first real-world run on another project:
a page-object locator typo ('buton'), which the analyzer called a product bug, unflagged (v0.2.0)."""

import os
import unittest
from pathlib import Path

from tfa import gate, guardrails
from tfa.case import from_files
from tfa.schema import Verdict
from tfa.signature import extract, short_test
from tfa.tools import Tools

FIX = Path(__file__).parent / "fixtures" / "playwright_ts"


def case():
    return from_files(FIX / "junit.xml", diff=FIX / "diff.patch", source_dir=FIX / "source")


class PlaywrightTsTests(unittest.TestCase):
    def tearDown(self):
        os.environ.pop("TFA_TEST_PATHS", None)

    def test_short_id_keeps_the_spec_file(self):
        self.assertEqual(short_test("delete-article.spec.ts::Delete Article › user can delete"),
                         "delete-article.spec.ts::Delete Article › user can delete")

    def test_the_failing_test_source_is_found_by_its_title(self):
        c = case()
        out = Tools(c).call("get_test_source", {"test": c.report.failures[0].test})
        self.assertIn("user can delete their own article", out)
        self.assertIn("await articlePage.deleteArticle();", out)
        self.assertNotIn("opening a deleted article", out)

    def test_the_awaited_get_by_role_locator_is_read(self):
        self.assertIn("getByRole('buton', { name: /Delete Article/i }).first()", extract(case()).locators)

    def test_a_page_object_change_is_related_and_counts_as_test_code(self):
        sig = extract(case())
        self.assertEqual(sig.related_files, ["pages/ArticlePage.ts"])
        self.assertEqual(gate.cause_side(sig), "test")

    def test_a_product_bug_verdict_is_flagged(self):
        v = Verdict(category="product_bug", confidence=0.95, root_cause="the delete button is not rendered", evidence=["a"])
        self.assertEqual(guardrails.side_conflict(v, extract(case())), "test")

    def test_declared_test_paths_override_the_guess(self):
        os.environ["TFA_TEST_PATHS"] = "tests/ pages/ utils/"
        self.assertTrue(gate._is_test("utils/api-client.ts"))
        self.assertFalse(gate._is_test("src/app.ts"))
        os.environ["TFA_TEST_PATHS"] = "tests/"
        self.assertFalse(gate._is_test("pages/ArticlePage.ts"))


class EmptyRerunTests(unittest.TestCase):
    """Real-world run 4: the rerun step found no tests, and the tool reported every failure as
    'passed on rerun', so the model called a login failure flaky."""

    def test_an_empty_rerun_is_not_reported_as_passing(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            empty = Path(d) / "rerun.xml"
            empty.write_text('<?xml version="1.0"?><testsuites tests="0" failures="0"></testsuites>')
            c = from_files(FIX / "junit.xml", rerun_xml=empty, diff=FIX / "diff.patch", source_dir=FIX / "source")
            out = Tools(c).call("get_rerun_result", {})
            self.assertIn("incomplete", out)
            self.assertNotIn("passed on rerun", out)
            from tfa import guardrails
            self.assertIsNone(guardrails.rerun_passes(c))
            self.assertEqual(extract(c).rerun, "unknown")


if __name__ == "__main__":
    unittest.main()
