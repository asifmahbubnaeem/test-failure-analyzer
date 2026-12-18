#!/usr/bin/env python3
"""Is a changed file related to the failure, or is it noise? Measured before it may gate anything.

    python3 evals/relevance.py --history ../tfa-failure-lab/history --cases ../tfa-failure-lab/cases \
                               --lab ../tfa-failure-lab --out evals/relevance-normal.md

A run's diff mixes the change that caused the failure with unrelated changes. File-based gate
fields failed because they could not tell the two apart (evals/gate-field-rates.md). This defines
a generic relevance check and measures it on ordinary history only, in three steps:

  1. accuracy against the lab's ground truth: does it keep the cause's files and drop the
     injected noise file? (Kamal Mosadegh's extraction-error count, for this field)
  2. the derived field "cause side" (app / test / both / unknown, from related files only):
     how often it differs within a cause vs across causes. It earns the gate only if across >> within.
  3. gate survival of rule B (rerun + server) plus cause side, as in evals/gate.py.

A file is related when either holds:
  - it is a failing test's own module (tests.test_suites.test_cart -> .../test_suites/test_cart.py)
  - its changed lines (and hunk headers) share a meaningful word with the failure: failing test
    names, normalised error messages, awaited locators. Generic words are ignored (STOP).
An unknown cause side (no related file) never rejects.
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import gate  # noqa: E402
from tfa import history as hist  # noqa: E402
from tfa.case import load  # noqa: E402
from tfa.memory import THRESHOLD  # noqa: E402
from tfa.retrieve import features, similarity  # noqa: E402
from tfa.signature import extract  # noqa: E402

# Words too generic to link a change to a failure: test machinery, Playwright, Python, git.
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
    """Changed lines and hunk-header context per file."""
    out, cur = {}, None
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


def failure_words(sig) -> set[str]:
    text = " ".join(sig.tests) + " " + " ".join(sig.errors) + " " + " ".join(sig.locators)
    return words(text)


def test_modules(sig) -> set[str]:
    """'test_checkout::test_x' -> 'test_checkout.py'."""
    return {t.split("::")[0] + ".py" for t in sig.tests if "::" in t}


def related_files(sig, diff: str) -> dict[str, str]:
    """{file: why} for changed files the check links to the failure."""
    fw, mods = failure_words(sig), test_modules(sig)
    out = {}
    for f, text in diff_by_file(diff).items():
        if f.rsplit("/", 1)[-1] in mods:
            out[f] = "failing test's own file"
            continue
        shared = sorted(fw & words(text))
        if shared:
            out[f] = "shares " + ", ".join(shared[:4])
    return out


def side(files) -> str | None:
    app = any(f.startswith("shop/") for f in files)
    tst = any(f.startswith("suite/") for f in files)
    return {(True, True): "both", (True, False): "app", (False, True): "test"}.get((app, tst))


class Rel(gate.Item):
    def __init__(self, name, sig, label, diff, noise_files):
        super().__init__(name, sig, label, diff, noise_files)
        self.diff = diff
        self.related = related_files(sig, diff)
        self.noise = set(diff_by_file(diff)) - self.cause_files

    def value(self, field):
        if field == "cause side":
            return side(self.related)
        return super().value(field)

    def truth(self, field):
        if field == "cause side":
            return side(self.cause_files)
        return super().truth(field)


def why(a, b, field):
    if field != "cause side":
        return gate.why(a, b, field)
    for x in (a, b):
        if x.value(field) != x.truth(field):
            return f"misread ({x.name}: read {x.value(field)}, truly {x.truth(field)})"
    return "different"


def build(history, cases, lab, cls=Rel):
    nf = gate.noise_files(lab)
    past = [cls(r.record_id, r.signature, json.loads((history / r.record_id / "label.json").read_text()),
                (history / r.record_id / "diff.patch").read_text(), nf) for r in hist.build(history)]
    items = []
    for d in sorted(cases.glob("case-*")):
        c = load(d)
        items.append(cls(d.name, extract(c), json.loads((d / "label.json").read_text()), c.diff, nf))
    return past, items


def passes(a, b, fields):
    out = []
    for f in fields:
        x, y = a.value(f), b.value(f)
        if x is not None and y is not None and x != y:
            out.append(f)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--history", required=True, type=Path)
    ap.add_argument("--cases", required=True, type=Path)
    ap.add_argument("--lab", required=True, type=Path)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    past, cases = build(args.history, args.cases, args.lab)

    L = ["# Is the changed file related to the failure? Measured on ordinary history", "",
         "Computed from signatures, diffs and lab ground truth only; no model ran. The fresh decoy set is not used here.", "",
         "## 1. Accuracy against ground truth", "",
         "| Record | Scenario | Cause files kept | Noise file kept | Cause side: read / true | Why related |",
         "| --- | --- | --- | --- | --- | --- |"]
    kept_cause = total_cause = kept_noise = total_noise = side_right = n = 0
    for x in cases + past:
        cause = x.cause_files
        k = len(cause & set(x.related))
        kn = len(x.noise & set(x.related))
        kept_cause += k; total_cause += len(cause); kept_noise += kn; total_noise += len(x.noise)
        ok = x.value("cause side") == x.truth("cause side")
        side_right += ok; n += 1
        L.append(f"| {x.name} | {x.scenario} | {k}/{len(cause)} | {kn}/{len(x.noise)} | "
                 f"{x.value('cause side')} / {x.truth('cause side')}{'' if ok else ' (WRONG)'} | "
                 + "; ".join(f"{f.rsplit('/', 1)[-1]}: {w}" for f, w in x.related.items()) + " |")
    L += ["", f"Cause files kept: {kept_cause} of {total_cause}. Noise files kept: {kept_noise} of {total_noise}. "
          f"Cause side read right: {side_right} of {n} records (cases and past failures).", "",
          "## 2. Does cause side differ more across causes than within one?", "",
          "| Field | Differs, same cause | Differs, different cause category | Per category of the case |",
          "| --- | --- | --- | --- |"]
    for f in ("rerun", "server", "cause side"):
        same, cross, per = [0, 0], [0, 0], {}
        for c in cases:
            for p in past:
                x, y = c.value(f), p.value(f)
                if x is None or y is None:
                    continue
                d = x != y
                if p.scenario == c.scenario:
                    same[0] += d; same[1] += 1
                elif p.category != c.category:
                    cross[0] += d; cross[1] += 1
                    k = per.setdefault(c.category, [0, 0]); k[0] += d; k[1] += 1
        pct = lambda a: f"{a[0]}/{a[1]} ({a[0] / a[1]:.0%})" if a[1] else "0/0"
        L.append(f"| {f} | {pct(same)} | {pct(cross)} | " + ", ".join(f"{k} {v[0]}/{v[1]}" for k, v in sorted(per.items())) + " |")

    L += ["", "## 3. Gate survival", "",
          "| Rule | True repeats rejected | misread | different | Unrelated rejected | True repeat first and shown |",
          "| --- | --- | --- | --- | --- | --- |"]
    detail = []
    for rule, fields in (("B rerun + server", ["rerun", "server"]),
                         ("E rerun + server + cause side", ["rerun", "server", "cause side"])):
        rej, mis, dif, ur, ua, first = 0, 0, 0, 0, 0, 0
        for c in cases:
            q = features(c.sig)
            kept = []
            for p in past:
                bad = passes(c, p, fields)
                if p.scenario == c.scenario and bad:
                    rej += 1
                    for f in bad:
                        r = why(c, p, f)
                        mis += r.startswith("misread"); dif += r.startswith("different")
                        detail.append(f"| {rule} | {c.name} | {c.scenario} | {f} | {c.value(f)} | {p.value(f)} | {r} |")
                elif p.scenario != c.scenario:
                    ua += 1; ur += bool(bad)
                if not bad:
                    kept.append((similarity(q, features(p.sig)), p))
            kept.sort(key=lambda t: -t[0])
            first += bool(kept and kept[0][1].scenario == c.scenario and kept[0][0] >= THRESHOLD)
        L.append(f"| {rule} | {rej} of {len(cases)} | {mis} | {dif} | {ur} of {ua} | {first} of {len(cases)} |")
    if detail:
        L += ["", "| Rule | Case | Scenario | Field | Case value | Past value | Why |", "| --- | --- | --- | --- | --- | --- | --- |"] + detail
    text = "\n".join(L) + "\n"
    print(text)
    if args.out:
        args.out.write_text(text)
        print(f"Saved: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
