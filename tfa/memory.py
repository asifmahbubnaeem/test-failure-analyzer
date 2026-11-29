"""The agent's memory of resolved failures: which past failures look like this one, and why.

Wraps a retriever with the two rules that keep it useful and honest:
  - a cut-off: matches below it are not shown in the first message (a weak match is more likely
    to mislead than to help; on the eval set no wrong match scores above 0.5 with the keyword
    retriever, every non-flaky true match above 0.9);
  - an exclusion, for the eval's new-failure mode: the case's own scenario is never shown, so the
    agent can only meet unrelated past failures.
Each match says what it shares with this run, so the model can check it rather than copy it.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from tfa.retrieve import Match, features
from tfa.signature import Signature

THRESHOLD = 0.6
SHOWN = 3  # in the first message
SEARCHED = 5  # by the search_history tool

_PART_NAMES = {
    "test": "failing tests",
    "locator": "awaited locators",
    "server": "server errors",
    "exception": "app exceptions",
    "error": "error messages",
}


@dataclass(frozen=True)
class Memory:
    retriever: object  # anything with search(sig, k, exclude_scenario) -> list[Match]
    threshold: float = THRESHOLD
    exclude_scenario: str | None = None

    def excluding(self, scenario: str | None) -> "Memory":
        return replace(self, exclude_scenario=scenario)

    def similar(self, sig: Signature) -> list[Match]:
        """What the first message shows: the closest matches above the cut-off."""
        return [m for m in self.retriever.search(sig, SHOWN, self.exclude_scenario) if m.score >= self.threshold]

    def search(self, sig: Signature) -> list[Match]:
        """What the tool returns: the closest matches whatever their score."""
        return self.retriever.search(sig, SEARCHED, self.exclude_scenario)


def shared(query: Signature, match: Match, limit: int = 3) -> str:
    """The parts this run has in common with a past failure, e.g. 'failing tests: test_cart::x'."""
    q, r = features(query), features(match.record.signature)
    parts = []
    for key, name in _PART_NAMES.items():
        common = sorted(q.get(key, set()) & r.get(key, set()))
        if common:
            more = f" (+{len(common) - limit} more)" if len(common) > limit else ""
            parts.append(f"{name}: " + ", ".join(common[:limit]) + more)
    if query.rerun == match.record.signature.rerun and query.rerun != "unknown":
        parts.append(f"rerun: {query.rerun}")
    return "; ".join(parts) or "nothing specific"


def describe(query: Signature, matches: list[Match]) -> str:
    if not matches:
        return "No similar past failure on record."
    lines = []
    for m in matches:
        lines.append(f"- similarity {m.score:.2f}: resolved as {m.record.resolution()}\n"
                     f"  In common with this run: {shared(query, m)}")
    return "\n".join(lines)
