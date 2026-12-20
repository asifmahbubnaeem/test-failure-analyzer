"""Deterministic checks applied after the model answers.

The model investigates and explains; these rules enforce signals we trust more than an 8B model's
reading of them. Each rule is small, has a test, and records when it fired, so an eval can report
the model's own accuracy next to the accuracy with guardrails.
"""
from __future__ import annotations

import json
from dataclasses import replace

from tfa.case import Case
from tfa.gate import cause_side
from tfa.schema import CATEGORIES, DEFINITIONS, Verdict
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


# ---- root-cause check -----------------------------------------------------------------------
# The model sometimes writes the right diagnosis and then picks the wrong label, e.g. "the app
# checks for None instead of empty strings, so no error is shown" labelled test_bug. A separate
# short call asks which category the root cause sentence alone describes.
# Replayed on 72 recorded verdicts, using that answer to override the verdict fixed 1 case and
# broke 2: the same model misreads the sentence as often as it mislabels the verdict. So a
# disagreement is a flag for a person to review, not an override. Only product_bug vs test_bug
# is flagged: that is where the mistake was seen, and a root cause like "the cart API returns
# 500" read on its own says environment even for a flaky run.
REVIEWABLE = {"product_bug", "test_bug"}
ROOT_SCHEMA = {"type": "object", "properties": {"category": {"type": "string", "enum": list(CATEGORIES)}},
               "required": ["category"]}
ROOT_PROMPT = (
    "Failure categories:\n" + "\n".join(f"- {c}: {DEFINITIONS[c]}" for c in CATEGORIES)
    + "\n\nA failed CI test run was investigated and this root cause was found:\n{root_cause}\n\n"
    "Which category does this root cause describe? Judge only the sentence above. Answer as JSON."
)


def root_cause_category(verdict: Verdict, client) -> tuple[str | None, object]:
    """The category the model gives the root cause sentence alone, and the reply (for timing)."""
    reply = client.chat([{"role": "user", "content": ROOT_PROMPT.format(root_cause=verdict.root_cause)}],
                        json_schema=ROOT_SCHEMA)
    try:
        category = json.loads(reply.content).get("category")
    except (json.JSONDecodeError, AttributeError):
        category = None
    return (category if category in CATEGORIES else None), reply


def side_conflict(verdict: Verdict, sig) -> str | None:
    """The side of the related change ("app" or "test") when the verdict blames the other side.

    A test_bug verdict whose only change related to the failure is in app code, or a product_bug
    verdict whose only related change is in test code, is flagged for review, not changed: on the
    lab both models' most common mistake was finding the right changed line and blaming the wrong
    side (evals/results/model-comparison-qwen3-llama3.1.md). Replayed there, it flagged 7 of 13
    wrong verdicts and none of 35 right ones; in-sample, since tfa.relevance was written on the lab.
    No related file, or related changes on both sides, raises nothing."""
    side = cause_side(sig)
    if verdict.category == "test_bug" and side == "app":
        return "app"
    if verdict.category == "product_bug" and side == "test":
        return "test"
    return None


def needs_review(verdict: Verdict, root_category: str | None) -> bool:
    """True when the verdict and its own root cause point to different sides of product vs test."""
    return bool(root_category and root_category != verdict.category
                and {root_category, verdict.category} <= REVIEWABLE)
