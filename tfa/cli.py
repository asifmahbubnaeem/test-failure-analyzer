"""Command line: analyze one failed CI run and write the verdict.

    python -m tfa analyze --junit reports/junit.xml [--rerun reports/rerun.xml] [--test-log test_log.txt]
                          [--app-log shop.log] [--diff diff.patch] [--source src/] [--history DIR]
                          [--markdown verdict.md] [--json verdict.json]

The verdict is advice for a person: the command exits 0 even when it can't analyze (no failures,
model unreachable), so it never fails the pipeline it reports on. It says why in its output.
"""

from __future__ import annotations

import argparse
import os
import json
import sys
import time
from pathlib import Path

from tfa import __version__, agent
from tfa.case import from_files
from tfa.llm import Ollama
from tfa.schema import InvalidVerdict

LABELS = {
    "product_bug": "Product bug",
    "test_bug": "Test bug",
    "flaky": "Flaky test",
    "environment": "Environment problem",
    "infra": "CI infrastructure problem",
}
WHO = {
    "product_bug": "the application's code",
    "test_bug": "the test code or test data",
    "flaky": "test stability (rerun or quarantine; no code change explains it)",
    "environment": "the test environment's setup or configuration",
    "infra": "the CI runner",
}


def render(verdict: dict | None, usage: dict | None, case, model: str, note: str = "") -> str:
    """The comment a person reads: verdict first, then why, then how sure."""
    failed = len(case.report.failures)
    head = "### Test Failure Analyzer"
    if verdict is None:
        return f"{head}\n\n{note}\n"
    lines = [
        head, "",
        f"**{LABELS.get(verdict['category'], verdict['category'])}**: {verdict['root_cause']}", "",
        f"Look at: {WHO.get(verdict['category'], 'the failing tests')}. "
        f"{failed} test{'s' if failed != 1 else ''} failed; model confidence {verdict['confidence']:.0%}.", "",
    ]
    if usage and usage.get("memory_conflict") and not usage.get("memory_reconciled"):
        c = usage["memory_conflict"]
        lines += [f"> **Needs review:** this investigation found a {LABELS[c['own']].lower()}, but a similar past "
                  f"failure was resolved as a {LABELS[c['past']].lower()}. One of them is wrong; check which "
                  "before acting.", ""]
    elif usage and usage.get("side_conflict"):
        s = usage["side_conflict"]
        where = {"app": "application code", "test": "test code"}[s["related_change"]]
        lines += [f"> **Needs review:** the verdict says {LABELS[s['verdict']].lower()}, but the only change "
                  f"related to this failure is in {where} ({', '.join(f'`{f}`' for f in s['files'])}). "
                  "Check which side is at fault before acting.", ""]
    elif usage and usage.get("memory_reconciled"):
        r = usage["memory_reconciled"]
        lines += [f"> **Needs review:** a similar past failure was resolved as a {LABELS[r['past']].lower()}, "
                  f"while this investigation found a {LABELS[r['own']].lower()}. After weighing both against "
                  f"this run, the verdict is: {LABELS[r['final']].lower()}. Check which before acting.", ""]
    elif usage and usage.get("needs_review") and usage.get("root_cause_category") in LABELS:
        lines += [f"> **Needs review:** the root cause reads like a {LABELS[usage['root_cause_category']].lower()}, "
                  f"but the verdict says {LABELS[verdict['category']].lower()}. Check which before acting.", ""]
    if verdict.get("evidence"):
        lines += ["Evidence:", *[f"- {e}" for e in verdict["evidence"]], ""]
    details = []
    if usage:
        if usage.get("memory_shown"):
            agree = {True: ", agrees", False: ", disagrees"}.get(usage.get("memory_agrees"), "")
            details.append("similar past failure on record: " + ", ".join(
                f"{rid} (similarity {score:.2f})" for rid, score in usage["memory_shown"]) + agree)
        if usage.get("memory_gated"):
            details.append("set aside as not the same cause: " + ", ".join(
                f"{rid} (similarity {score:.2f}, differs in {', '.join(why)})" for rid, score, why in usage["memory_gated"]))
        if usage.get("guardrails"):
            details.append("rules applied: " + ", ".join(usage["guardrails"]))
        details.append(f"{usage.get('tool_calls', 0)} tool calls, {usage.get('seconds', 0):.0f} s")
    lines += [f"<sub>{model}, tfa {__version__}; " + "; ".join(details)
              + ". AI triage: a starting point for a person, not a decision.</sub>", ""]
    return "\n".join(lines)


def analyze(args: argparse.Namespace) -> int:
    if args.test_paths:
        os.environ["TFA_TEST_PATHS"] = args.test_paths
    case = from_files(args.junit, rerun_xml=args.rerun, test_log=args.test_log, app_log=args.app_log,
                      page_dir=args.page_dumps,
                      diff=args.diff, source_dir=args.source)
    verdict = usage = None
    note = ""
    if not case.report.failures:
        note = "No failing tests in the JUnit report: nothing to analyze."
    else:
        memory = None
        if args.history and Path(args.history).is_dir():
            from tfa import history
            from tfa.memory import Memory
            from tfa.retrieve import KeywordRetriever
            memory = Memory(KeywordRetriever(history.build(Path(args.history))))
        trace: list = []
        t0 = time.time()
        try:
            v, usage = agent.investigate(case, Ollama(args.model, args.ollama_url), trace, memory=memory)
            verdict = v.to_dict()
        except (InvalidVerdict, RuntimeError) as e:
            note = f"Could not analyze this run: {e}"
        if args.trace:
            Path(args.trace).write_text("\n".join(json.dumps(t) for t in trace) + "\n")
        print(f"analyzed in {time.time() - t0:.0f} s", file=sys.stderr)
    md = render(verdict, usage, case, args.model, note)
    print(md)
    if args.markdown:
        Path(args.markdown).write_text(md)
    if args.json:
        Path(args.json).write_text(json.dumps({"verdict": verdict, "usage": usage, "note": note,
                                               "model": args.model, "tfa_version": __version__}, indent=2) + "\n")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="tfa", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    a = sub.add_parser("analyze", help="analyze one failed CI run")
    a.add_argument("--junit", required=True, type=Path, help="JUnit XML of the run")
    a.add_argument("--rerun", type=Path, help="JUnit XML of rerunning the failed tests once")
    a.add_argument("--test-log", type=Path, help="the test runner's output")
    a.add_argument("--app-log", type=Path, help="the application's log")
    a.add_argument("--diff", type=Path, help="what changed in this run, as a diff")
    a.add_argument("--source", type=Path, help="folder with the tested code (tests/ and app code)")
    a.add_argument("--test-paths", help="space-separated folders/files that are test code, e.g. 'tests/ pages/ utils/' "
                   "(default: guessed from common names such as tests/, e2e/, pages/, fixtures/)")
    a.add_argument("--page-dumps", type=Path, help="folder of page dumps: one text file per failed test")
    a.add_argument("--history", type=Path, help="folder of resolved past failures, to remember them")
    a.add_argument("--model", default="qwen3:8b")
    a.add_argument("--ollama-url", default="http://localhost:11434")
    a.add_argument("--markdown", type=Path, help="write the verdict as Markdown here")
    a.add_argument("--json", type=Path, help="write the verdict and run details as JSON here")
    a.add_argument("--trace", type=Path, help="write the step-by-step trace (JSON lines) here")
    args = ap.parse_args(argv)
    return analyze(args)
