"""Which changed files are related to the failure, and which are just other changes in the run?

A run's diff mixes the change that broke something with unrelated ones. Matching on "which kind
of file changed" failed for that reason: the unrelated change decided the answer as often as the
cause did (evals/gate-field-rates.md). A changed file counts as related when either holds:

  - it is a failing test's own module (test_checkout::test_x -> .../test_checkout.py)
  - its changed lines or hunk headers share a meaningful word with the failure: the failing
    test names, the normalised error messages, the locators a test waited for.

Words are split on snake_case and camelCase, kept at 4+ letters, and generic test-machinery words
are ignored (STOP). Nothing related is a valid answer ("unknown"), never a guess.
Measured on the lab's ordinary history: cause files kept 21 of 24, unrelated changes kept 0 of 36
(evals/relevance-normal.md). Plain word matching: a cause that shares no word with its failure
(a typo in a data file) is not found.
"""

from __future__ import annotations

import re

from tfa import testnames

STOP = set("""
test tests suite suites page pages wait waits waiting until timeout timeouts exceeded error errors
assert assertion assertionerror expected got call log click locator locators resolved element visible
attempting action self return none true false def class import from with that this then when what
data string value values item items should fail failed failure chromium playwright impl get set
""".split())
_TOKEN = re.compile(r"[A-Za-z][a-z]+|[A-Z]+(?![a-z])")


def words(text: str) -> set[str]:
    """Lower-case words of 4+ letters, split on snake_case and camelCase, generic words dropped."""
    return {w.lower() for w in _TOKEN.findall(text) if len(w) >= 4} - STOP


def diff_by_file(diff: str) -> dict[str, str]:
    """Changed lines and hunk-header context, per file."""
    out: dict[str, str] = {}
    cur = None
    for line in diff.splitlines():
        m = re.match(r"diff --git a/(\S+) b/", line)
        if m:
            cur = m.group(1)
            out[cur] = ""
        elif cur and line.startswith("@@"):
            out[cur] += line.split("@@")[-1] + "\n"
        elif cur and line[:1] in "+-" and not line.startswith(("+++", "---")):
            out[cur] += line[1:] + "\n"
    return out


def related_files(tests: list[str], errors: list[str], locators: list[str], diff: str) -> dict[str, str]:
    """{file: why} for the changed files linked to the failure. tests are short ids
    ('test_checkout::test_x'), errors normalised first lines, locators as awaited."""
    fw = words(" ".join(tests) + " " + " ".join(errors) + " " + " ".join(locators))
    modules = {testnames.module_basename(t.split("::")[0]) if testnames.is_js(t.split("::")[0])
               else t.split("::")[0] + ".py" for t in tests if "::" in t}
    out = {}
    for f, text in diff_by_file(diff).items():
        if f.rsplit("/", 1)[-1] in modules:
            out[f] = "failing test's own file"
            continue
        shared = sorted(fw & words(text))
        if shared:
            out[f] = "shares " + ", ".join(shared[:4])
    return out
