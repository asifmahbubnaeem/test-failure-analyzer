"""The agent's memory of resolved failures: which past failures look like this one, and why.

Wraps a retriever with the rules that keep it useful and honest:
  - a gate: a past failure that differs in a detail that decides the cause (rerun, server errors,
    which side the related change was on) is not a repeat, whatever its score (tfa.gate);
  - a cut-off: matches below it are not shown in the first message (a weak match is more likely
    to mislead than to help; on the eval set no wrong match scores above 0.5 with the keyword
    retriever, every non-flaky true match above 0.9);
  - an exclusion, for the eval's new-failure mode: the case's own scenario is never shown, so the
    agent can only meet unrelated past failures.
Each match says what it shares with this run, so the model can check it rather than copy it.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from tfa import gate as cause_gate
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
    gate: bool = True  # drop past failures that differ in a cause-deciding detail (tfa.gate)

    def excluding(self, scenario: str | None) -> "Memory":
        return replace(self, exclude_scenario=scenario)

    def _ranked(self, sig: Signature) -> list[Match]:
        n = len(getattr(self.retriever, "records", [])) or SEARCHED
        return self.retriever.search(sig, n, self.exclude_scenario)

    def _kept(self, sig: Signature) -> list[Match]:
        ranked = self._ranked(sig)
        return [m for m in ranked if not cause_gate.mismatches(sig, m.record.signature)] if self.gate else ranked

    def similar(self, sig: Signature) -> list[Match]:
        """What the first message shows: the closest matches that pass the gate, above the cut-off."""
        return [m for m in self._kept(sig)[:SHOWN] if m.score >= self.threshold]

    def search(self, sig: Signature) -> list[Match]:
        """What the tool returns: the closest matches that pass the gate, whatever their score."""
        return self._kept(sig)[:SEARCHED]

    def gated(self, sig: Signature) -> list[tuple[Match, list[str]]]:
        """Past failures above the cut-off that the gate set aside, with the details that differ.
        A removal shows nowhere else, so callers record these."""
        if not self.gate:
            return []
        out = []
        for m in self._ranked(sig):
            if m.score < self.threshold:
                break
            why = cause_gate.mismatches(sig, m.record.signature)
            if why:
                out.append((m, why))
        return out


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
