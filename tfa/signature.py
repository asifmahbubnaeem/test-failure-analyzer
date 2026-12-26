"""A failure signature: what failed, described the same way every time the same failure happens.

Built by code from a case's CI files, never by a model, so a repeat of a failure gets the same
signature and can be found again. Run-to-run noise is normalised away: timings, memory addresses,
hosts and ports, client ports in logs, absolute counts.

The signature describes the failure only. It never contains the verdict or a root cause: those
live in a history record's resolution, next to the signature.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from tfa.case import Case
from tfa.parsers import logs
from tfa import testnames
from tfa.relevance import related_files

_PARAM = re.compile(r"\[.*\]$")
_PY_PREFIX = re.compile(r"\b(?:[a-z_][\w]*\.)+(?=[A-Z]\w*(?:Error|Exception)\b)")  # playwright._impl._errors.
_HEX = re.compile(r"\b0x[0-9a-fA-F]+\b")
_HOST = re.compile(r"\b(?:https?://)?(?:\d{1,3}(?:\.\d{1,3}){3}|localhost)(?::\d+)?")
_NUM = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?:ms|s)?\b")
_LOCATOR = re.compile(r"waiting for (?:(?:locator|selector)\(?\s*[\"']?(.+?)[\"']?\)?|(getBy\w+\(.+\)(?:\.\w+\(.*?\))*))\s*(?:to be \w+)?\s*$")
_SPACE = re.compile(r"\s+")
MESSAGE_CAP = 160


def short_test(test_id: str) -> str:
    """'tests.test_suites.test_cart::test_x[chromium]' -> 'test_cart::test_x';
    'e2e/cart.spec.ts::Cart › adds an item' -> 'cart.spec.ts::Cart › adds an item'."""
    module, _, name = test_id.rpartition("::")
    return f"{testnames.short_module(module)}::{_PARAM.sub('', name)}" if module else _PARAM.sub("", name)


def normalise(text: str) -> str:
    """One line, with the parts that change between runs of the same failure replaced."""
    first = text.strip().splitlines()[0] if text.strip() else ""
    first = _PY_PREFIX.sub("", first)
    first = _HEX.sub("<addr>", first)
    first = _HOST.sub("<host>", first)
    first = _NUM.sub("<n>", first)
    return _SPACE.sub(" ", first).strip()[:MESSAGE_CAP]


def locators(text: str) -> list[str]:
    """Locators a timed-out step was waiting for: in a timeout, the most telling detail."""
    found = []
    for line in text.splitlines():
        m = _LOCATOR.search(line.strip())
        if m:
            loc = (m.group(1) or m.group(2) or "").strip()
            loc = loc if m.group(2) else loc.rstrip('")\'')
            if loc and loc not in found:
                found.append(loc)
    return found


def changed_files(diff: str) -> list[str]:
    return sorted(set(re.findall(r"(?m)^diff --git a/(\S+) b/", diff)))


def _rerun(case: Case) -> str:
    if case.rerun is None or not case.report.failures:
        return "unknown"
    failed = {_PARAM.sub("", f.test) for f in case.report.failures}
    if case.rerun.tests < len(failed):
        return "unknown"
    again = {_PARAM.sub("", f.test) for f in case.rerun.failures}
    passed = len(failed - again)
    return "all failed again" if passed == 0 else ("all passed" if passed == len(failed) else "some passed")


def _server_errors(app_log: str) -> list[str]:
    """'POST /api/cart/{item}: some calls failed' -- the share, not the count, which varies by run."""
    out = []
    for row in logs.endpoint_error_rates(app_log):
        m = re.match(r"(.+): (\d+) of (\d+) calls failed", row)
        if m:
            failed, total = int(m.group(2)), int(m.group(3))
            out.append(f"{m.group(1)}: {'all' if failed == total else 'some'} calls failed")
    return out


def _app_exceptions(app_log: str) -> list[str]:
    seen = []
    for row in logs.exception_summary(app_log):
        text = normalise(row.split("x ", 1)[-1])
        if text not in seen:
            seen.append(text)
    return seen


@dataclass(frozen=True)
class Signature:
    tests: list[str] = field(default_factory=list)  # short names, sorted
    errors: list[str] = field(default_factory=list)  # normalised first lines, distinct
    locators: list[str] = field(default_factory=list)
    rerun: str = "unknown"  # all failed again | some passed | all passed | unknown
    files: list[str] = field(default_factory=list)  # changed in this run
    server_errors: list[str] = field(default_factory=list)
    app_exceptions: list[str] = field(default_factory=list)
    related_files: list[str] = field(default_factory=list)  # changed files linked to the failure (tfa.relevance)

    def to_dict(self) -> dict:
        return asdict(self)

    def as_text(self) -> str:
        """Compact text: what a retriever indexes and what the agent is shown."""
        parts = [
            f"Failing tests ({len(self.tests)}): " + ", ".join(self.tests[:8])
            + (f" and {len(self.tests) - 8} more" if len(self.tests) > 8 else ""),
            "Errors: " + " | ".join(self.errors[:4]),
        ]
        if self.locators:
            parts.append("Waiting for: " + ", ".join(self.locators[:4]))
        parts.append(f"Rerun: {self.rerun}")
        if self.files:
            parts.append("Changed files: " + ", ".join(self.files))
        if self.server_errors:
            parts.append("Server errors: " + "; ".join(self.server_errors))
        if self.app_exceptions:
            parts.append("App exceptions: " + " | ".join(self.app_exceptions[:3]))
        return "\n".join(parts)


def extract(case: Case) -> Signature:
    failures = case.report.failures
    errors, locs = [], []
    for f in failures:
        text = normalise(f.message or f.details)
        if text and text not in errors:
            errors.append(text)
        for loc in locators(f.message + "\n" + f.details):
            if loc not in locs:
                locs.append(loc)
    tests = sorted({short_test(f.test) for f in failures})
    return Signature(
        tests=tests,
        errors=errors,
        locators=locs,
        rerun=_rerun(case),
        files=changed_files(case.diff),
        server_errors=_server_errors(case.app_log),
        app_exceptions=_app_exceptions(case.app_log),
        related_files=sorted(related_files(tests, errors, locs, case.diff)),
    )
