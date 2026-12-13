import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from tfa import cli
from tfa.case import from_files, load

from tests.test_agent import ScriptedModel, call

V2 = Path(__file__).parent / "fixtures" / "cases_v2"
VERDICT = json.dumps({"category": "environment", "confidence": 0.9,
                      "root_cause": "The shop cannot reach its Postgres database.",
                      "evidence": ["connection refused", "GET /inventory.html: 29 of 29 calls failed"]})


def files(case_id):
    d = V2 / case_id
    return ["--junit", str(d / "junit.xml"), "--rerun", str(d / "rerun.xml"), "--test-log", str(d / "test_log.txt"),
            "--app-log", str(d / "shop.log"), "--diff", str(d / "diff.patch"), "--source", str(d / "source")]


def run(argv, model):
    out, err = io.StringIO(), io.StringIO()
    with mock.patch("tfa.cli.Ollama", return_value=model), redirect_stdout(out), redirect_stderr(err):
        code = cli.main(["analyze", *argv])
    return code, out.getvalue()


class FromFilesTests(unittest.TestCase):
    def test_same_case_as_the_folder_loader(self):
        d = V2 / "case-0103"
        a = from_files(d / "junit.xml", rerun_xml=d / "rerun.xml", test_log=d / "test_log.txt",
                       app_log=d / "shop.log", diff=d / "diff.patch", source_dir=d / "source")
        b = load(d)
        self.assertEqual((a.report, a.rerun, a.test_log, a.app_log, a.diff, a.source_dir),
                         (b.report, b.rerun, b.test_log, b.app_log, b.diff, b.source_dir))

    def test_only_junit_is_required(self):
        c = from_files(V2 / "case-0103" / "junit.xml", rerun_xml=Path("/nope.xml"))
        self.assertTrue(c.report.failures)
        self.assertEqual((c.rerun, c.app_log, c.source_dir), (None, "", None))


class AnalyzeTests(unittest.TestCase):
    def test_writes_markdown_and_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            md, js = Path(tmp) / "v.md", Path(tmp) / "v.json"
            code, out = run([*files("case-0103"), "--markdown", str(md), "--json", str(js)],
                            ScriptedModel([call("finish")], VERDICT, root="environment"))
            self.assertEqual(code, 0)
            text = md.read_text()
            self.assertIn("**Environment problem**: The shop cannot reach its Postgres database.", text)
            self.assertIn("- connection refused", text)
            self.assertIn("not a decision", text)
            self.assertNotIn("Needs review", text)
            self.assertEqual(json.loads(js.read_text())["verdict"]["category"], "environment")
            self.assertEqual(out.strip(), text.strip())

    def test_review_flag_is_shown(self):
        tb = json.dumps({"category": "test_bug", "confidence": 0.8, "root_cause": "the app ignores empty input",
                         "evidence": ["x"]})
        _, out = run(files("case-0101"), ScriptedModel([call("finish")], tb, root="product_bug"))
        self.assertIn("**Needs review:**", out)
        self.assertIn("reads like a product bug", out)

    def test_no_failures_means_nothing_to_analyze(self):
        with tempfile.TemporaryDirectory() as tmp:
            j = Path(tmp) / "junit.xml"
            j.write_text('<testsuite tests="1"><testcase classname="t" name="ok"/></testsuite>')
            code, out = run(["--junit", str(j)], ScriptedModel())
            self.assertEqual(code, 0)
            self.assertIn("nothing to analyze", out)

    def test_unreachable_model_does_not_fail_the_pipeline(self):
        class Down:
            def chat(self, *a, **k):
                raise RuntimeError("Ollama call failed (http://localhost:11434): connection refused")
        code, out = run(files("case-0103"), Down())
        self.assertEqual(code, 0)
        self.assertIn("Could not analyze this run", out)

    def test_memory_is_used_when_history_is_given(self):
        model = ScriptedModel([call("get_rerun_result")], [call("finish")], VERDICT, root="environment")
        _, out = run([*files("case-0103"), "--history", str(V2)], model)
        self.assertIn("similar past failure on record: case-0103", out)


class MemoryAfterRenderTests(unittest.TestCase):
    def test_disagreement_is_explained(self):
        from tests.test_memory_after import answer
        case = load(V2 / "case-0101")
        usage = {"memory_reconciled": {"own": "test_bug", "past": "product_bug", "final": "test_bug"},
                 "needs_review": True, "memory_shown": [["hist-x", 0.93]], "memory_agrees": False,
                 "tool_calls": 2, "seconds": 100}
        text = cli.render(json.loads(answer("test_bug")), usage, case, "qwen3:8b")
        self.assertIn("resolved as a product bug, while this investigation found a test bug", text)
        self.assertIn("hist-x (similarity 0.93), disagrees", text)

    def test_conflict_without_reconcile_is_explained(self):
        from tests.test_memory_after import answer
        usage = {"memory_conflict": {"own": "test_bug", "past": "product_bug"}, "needs_review": True,
                 "memory_shown": [["hist-x", 0.93]], "memory_agrees": False, "tool_calls": 2, "seconds": 100}
        text = cli.render(json.loads(answer("test_bug")), usage, load(V2 / "case-0101"), "qwen3:8b")
        self.assertIn("this investigation found a test bug, but a similar past failure was resolved as a product bug", text)
        self.assertIn("**Test bug**", text)
