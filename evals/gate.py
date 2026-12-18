#!/usr/bin/env python3
"""Must-match gate survival: which past failures would a cause-aware gate throw out, and why.

    python3 evals/gate.py --history ../tfa-failure-lab/history --cases ../tfa-failure-lab/cases \
                          --lab ../tfa-failure-lab --out evals/gate-normal.md

A must-match gate removes a past failure before scoring when a field that decides the cause
differs. A wrong removal is silent: nothing in the output shows the candidate was ever there.
So this prints, per candidate rule (suggested by Kamal Mosadegh):

  1. true repeats rejected by the gate (the gate's cost), and for each, why:
       misread      a field was extracted wrongly (checked against the lab's ground truth)
       different    extracted correctly, and the two failures really differ in it
       noise        extracted correctly, but only because of the run's injected unrelated change:
                    read right, and irrelevant to the cause
  2. unrelated past failures the gate rejects (what it buys on ordinary history)
  3. whether the true repeat then ranks first and clears the cut-off

Ground truth comes from the lab, never from the signature: label.json's rerun_failures and
failing_tests, and the files each run's noise patch touched (scenarios/patches/noise-*.patch).
Run on ordinary history only; the fresh decoy set is scored after a rule is frozen.
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tfa import history as hist  # noqa: E402
from tfa.case import load  # noqa: E402
from tfa.memory import THRESHOLD  # noqa: E402
from tfa.retrieve import KeywordRetriever, features, similarity  # noqa: E402
from tfa.signature import changed_files, extract  # noqa: E402


# Fields that decide a cause, read from a signature.
def rerun_any_pass(sig):
    return {"all passed": True, "some passed": True, "all failed again": False}.get(sig.rerun)


def server_errors(sig):
    return bool(sig.server_errors)


def app_changed(sig):
    return any(f.startswith("shop/") for f in sig.files)


def test_changed(sig):
    return any(f.startswith("suite/") for f in sig.files)


FIELDS = {"rerun": rerun_any_pass, "server": server_errors, "app code": app_changed, "test code": test_changed}
RULES = {
    "A rerun": ["rerun"],
    "B rerun + server": ["rerun", "server"],
    "C rerun + server + app code": ["rerun", "server", "app code"],
    "D rerun + server + app code + test code": ["rerun", "server", "app code", "test code"],
}


class Item:
    """A case or a history record: its signature, and the lab's ground truth beside it."""

    def __init__(self, name, sig, label, diff, noise_files):
        self.name, self.sig, self.label = name, sig, label
        self.scenario, self.category = label["scenario"], label["category"]
        files = set(changed_files(diff))
        self.cause_files = files - noise_files.get(label.get("noise_patch", ""), set())

    def truth(self, field):
        """The field's true value, or None where the lab records no ground truth."""
        if field == "rerun":
            n = len(self.label.get("failing_tests", []))
            return None if not n else self.label["rerun_failures"] < n
        if field == "app code":
            return any(f.startswith("shop/") for f in self.cause_files)
        if field == "test code":
            return any(f.startswith("suite/") for f in self.cause_files)
        return None

    def value(self, field):
        return FIELDS[field](self.sig)


def why(a, b, field):
    """Why a gate field rejects the pair: misread, different, or noise."""
    for x in (a, b):
        t = x.truth(field)
        if field == "rerun" and t is not None and x.value(field) is not None and x.value(field) != t:
            return f"misread ({x.name}: read {x.value(field)}, truly {t})"
    if field in ("app code", "test code"):
        if a.truth(field) == b.truth(field):
            return "noise (equal once the injected unrelated change is removed)"
        return "different (differs in the cause's own files)"
    if field == "server":
        return "different (no ground truth recorded for server errors)"
    return "different"


def passes(a, b, fields):
    """The fields that reject the pair; empty when it passes. An unknown value never rejects."""
    out = []
    for f in fields:
        x, y = a.value(f), b.value(f)
        if x is not None and y is not None and x != y:
            out.append(f)
    return out


def noise_files(lab):
    out = {}
    for p in (lab / "scenarios" / "patches").glob("noise-*.patch"):
        out[p.stem] = set(changed_files(p.read_text()))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--history", required=True, type=Path)
    ap.add_argument("--cases", required=True, type=Path)
    ap.add_argument("--lab", required=True, type=Path)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()

    nf = noise_files(args.lab)
    records = hist.build(args.history)
    past = [Item(r.record_id, r.signature, json.loads((args.history / r.record_id / "label.json").read_text()),
                 (args.history / r.record_id / "diff.patch").read_text(), nf) for r in records]
    cases = []
    for d in sorted(args.cases.glob("case-*")):
        c = load(d)
        cases.append(Item(d.name, extract(c), json.loads((d / "label.json").read_text()), c.diff, nf))
    feats = {p.name: features(p.sig) for p in past}

    lines = ["# Must-match gate survival on ordinary history", "",
             f"{len(cases)} eval cases, each against the {len(past)} past failures. One past failure per "
             "scenario is the case's true repeat; the others are unrelated.",
             f"Cut-off in use: {THRESHOLD}. Computed from signatures and lab ground truth only; no model ran.", ""]
    summary = ["| Rule | True repeats rejected | of which misread | different | noise | Unrelated rejected "
               "| True repeat first and shown |", "| --- | --- | --- | --- | --- | --- | --- |"]
    base_first = None
    detail = []
    for rule, fields in [("none (today)", [])] + list(RULES.items()):
        rej, reasons, unrel_rej, unrel_all, first = 0, {"misread": 0, "different": 0, "noise": 0}, 0, 0, 0
        rows = []
        for c in cases:
            q = features(c.sig)
            kept = []
            for p in past:
                bad = passes(c, p, fields)
                if p.scenario == c.scenario:
                    if bad:
                        rej += 1
                        for f in bad:
                            r = why(c, p, f)
                            reasons[r.split()[0]] += 1
                            rows.append(f"| {c.name} | {c.scenario} | {f} | {c.value(f)} | {p.value(f)} | {r} |")
                else:
                    unrel_all += 1
                    unrel_rej += bool(bad)
                if not bad:
                    kept.append((similarity(q, feats[p.name]), p))
            kept.sort(key=lambda t: -t[0])
            first += bool(kept and kept[0][1].scenario == c.scenario and kept[0][0] >= THRESHOLD)
        if base_first is None:
            base_first = first
        summary.append(f"| {rule} | {rej} of {len(cases)} | {reasons['misread']} | {reasons['different']} "
                       f"| {reasons['noise']} | {unrel_rej} of {unrel_all} | {first} of {len(cases)} |")
        if rows:
            detail += ["", f"## {rule}: true repeats rejected", "",
                       "| Case | Scenario | Field | Case value | Past value | Why |", "| --- | --- | --- | --- | --- | --- |"]
            detail += rows
    lines += summary + ["", "A reason is counted once per rejecting field, so a pair rejected by two fields counts twice "
                        "in the reasons."] + detail
    text = "\n".join(lines) + "\n"
    print(text)
    if args.out:
        args.out.write_text(text)
        print(f"Saved: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
