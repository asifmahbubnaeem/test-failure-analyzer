import tempfile
import unittest
from pathlib import Path

from tfa import agent
from tfa.case import from_files, load
from tfa.tools import Tools

V2 = Path(__file__).parent / "fixtures" / "cases_v2"
DUMP = "URL: http://127.0.0.1:8000/checkout-step-one\nTitle: Lab Shop\n\nVisible text:\nCheckout: Your Information\n\nVisible form fields:\nfirstName = (empty)\n"


class PageDumpTests(unittest.TestCase):
    def setUp(self):
        self.case = load(V2 / "case-0101")
        self.test = self.case.report.failures[0].test
        name = self.test.rpartition("::")[2]
        self.case.page_dumps = {f"{name}.txt": DUMP}

    def test_the_tool_finds_a_dump_by_any_spelling_of_the_test(self):
        tools = Tools(self.case)
        self.assertIn("firstName = (empty)", tools.call("get_page_dump", {"test": self.test}))
        bare = self.test.rpartition("::")[2].split("[")[0]
        self.assertIn("firstName = (empty)", tools.call("get_page_dump", {"test": bare}))
        self.assertIn("No page dump for", tools.call("get_page_dump", {"test": "test_nothing"}))

    def test_the_overview_shows_the_first_failing_tests_page(self):
        self.assertIn("What the page showed when the first failing test failed", agent.overview(self.case))

    def test_no_dumps_no_section_and_a_plain_answer(self):
        self.case.page_dumps = {}
        self.assertNotIn("What the page showed", agent.overview(self.case))
        self.assertEqual(Tools(self.case).call("get_page_dump", {"test": self.test}),
                         "No page dumps were recorded for this run.")

    def test_loaded_from_a_case_folder_and_from_files(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "page").mkdir()
            (Path(d) / "page" / "test_x[chromium].txt").write_text(DUMP)
            (Path(d) / "junit.xml").write_text((V2 / "case-0101" / "junit.xml").read_text())
            self.assertEqual(list(load(Path(d)).page_dumps), ["test_x[chromium].txt"])
            c = from_files(Path(d) / "junit.xml", page_dir=Path(d) / "page")
            self.assertEqual(list(c.page_dumps), ["test_x[chromium].txt"])


if __name__ == "__main__":
    unittest.main()
