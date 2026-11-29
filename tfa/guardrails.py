"""Deterministic checks applied after the model answers.

The model investigates and explains; these rules enforce signals we trust more than an 8B model's
reading of them. Each rule is small, has a test, and records when it fired, so an eval can report
the model's own accuracy next to the accuracy with guardrails.
"""
from __future__ import annotations

from dataclasses import replace

from tfa.case import Case
from tfa.schema import Verdict
from tfa.tools import _test_key


def rerun_passes(case: Case) -> tuple[int, int] | None:
    """(failed tests that passed on rerun, failed tests), or None when no usable rerun exists."""
    if case.rerun is None or not case.report.failures:
        return None
    failed = {_test_key(f.test) for f in case.report.failures}
    if case.rerun.tests < len(failed):  # the rerun did not run every failed test; don't trust it
        return None
    again = {_test_key(f.test) for f in case.rerun.failures}
    return len(failed - again), len(failed)


def apply(case: Case, verdict: Verdict) -> tuple[Verdict, list[str]]:
    """Return the verdict after the rules, and the names of the rules that changed it."""
    fired = []
    passes = rerun_passes(case)
    if passes and passes[0] > 0 and verdict.category != "flaky":
        # A test that fails and then passes with no change in between is the standard definition
        # of a flaky test. A product bug, test bug or setup problem fails the same way every time.
        n, total = passes
        note = f"{n} of {total} failed tests passed when rerun with no change (guardrail: rerun-passed)"
        verdict = replace(verdict, category="flaky", evidence=[note, *verdict.evidence][:3])
        fired.append("rerun-passed")
    return verdict, fired
