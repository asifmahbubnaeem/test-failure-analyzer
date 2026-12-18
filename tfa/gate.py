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


def _is_test(path: str) -> bool:
    parts = path.split("/")
    name = parts[-1]
    return any(p in ("test", "tests", "suite", "spec", "e2e") for p in parts[:-1]) or \
        name.startswith("test_") or name.endswith(("_test.py", ".spec.ts", ".test.ts", ".spec.js", ".test.js"))


FIELDS = {"rerun": rerun_any_pass, "server errors": server_errors, "cause side": cause_side}


def mismatches(a: Signature, b: Signature) -> list[str]:
    """The cause-deciding details in which a and b differ. Empty: b may be a repeat of a."""
    out = []
    for name, read in FIELDS.items():
        x, y = read(a), read(b)
        if x is not None and y is not None and x != y:
            out.append(name)
    return out
