"""The must-match gate: a past failure that differs in a detail that decides the cause is not a repeat.

Similarity scores measure surface overlap. A near-miss (same tests, same errors, but the rerun
passed, or the real change was in the test instead of the app) scores as high as a true repeat
(evals/decoy-history/SCORES.md). The gate removes such a past failure before it can be shown,
whatever its score. Three details decide it, each kept only after it differed far more often
across causes than within one on ordinary history (evals/gate-field-rates.md,
evals/relevance-normal.md):

  rerun          did any failed test pass when rerun?
  server errors  did the app's server return errors?
  cause side     were the changes related to the failure in app code, test code, or both?

A detail that cannot be read (no rerun, no related file) never removes anything. Removing is
silent by nature, so callers record what was removed and why (Memory.gated).
Known cost: a flaky failure whose rerun happened to fail again is no longer matched by one that
passed on rerun (fl-cart-api-500 in the lab).
"""

from __future__ import annotations

import os
import re

from tfa.signature import Signature


def rerun_any_pass(sig: Signature) -> bool | None:
    return {"all passed": True, "some passed": True, "all failed again": False}.get(sig.rerun)


def server_errors(sig: Signature) -> bool:
    return bool(sig.server_errors)


def cause_side(sig: Signature) -> str | None:
    """app, test or both, from the changed files related to the failure; None when none are."""
    app = any(not _is_test(f) for f in sig.related_files)
    tst = any(_is_test(f) for f in sig.related_files)
    return {(True, True): "both", (True, False): "app", (False, True): "test"}.get((app, tst))


TEST_DIRS = {"test", "tests", "suite", "spec", "specs", "e2e", "__tests__", "cypress", "playwright",
             "pages", "page-objects", "pageobjects", "page_objects", "fixtures", "support", "test-utils"}


def test_paths() -> list[str]:
    """Paths a repository declares as test code (the Action's `test-paths`, the CLI's --test-paths):
    space-separated folders or files, e.g. "tests/ pages/ utils/". Needed where test helpers live
    in folders with ordinary names, or where the repository holds only tests."""
    return [p.strip().strip("/") for p in os.environ.get("TFA_TEST_PATHS", "").split() if p.strip("/ ")]


def _is_test(path: str) -> bool:
    declared = test_paths()
    if declared:
        return any(path == p or path.startswith(p + "/") for p in declared)
    parts = path.split("/")
    name = parts[-1]
    return any(p in TEST_DIRS for p in parts[:-1]) or name.startswith("test_") or \
        re.search(r"(_test\.py|\.(spec|test|cy)\.[cm]?[jt]sx?)$", name) is not None


FIELDS = {"rerun": rerun_any_pass, "server errors": server_errors, "cause side": cause_side}


def mismatches(a: Signature, b: Signature) -> list[str]:
    """The cause-deciding details in which a and b differ. Empty: b may be a repeat of a."""
    out = []
    for name, read in FIELDS.items():
        x, y = read(a), read(b)
        if x is not None and y is not None and x != y:
            out.append(name)
    return out
