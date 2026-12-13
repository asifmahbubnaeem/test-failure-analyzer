#!/usr/bin/env python3
"""Canary test: can the agent's check of a remembered answer actually disagree with it?

    python3 evals/canary.py make  --history ../tfa-failure-lab/history --out evals/canary-history
    python3 evals/run_eval.py --cases ../tfa-failure-lab/cases --predictor agent \
        --history evals/canary-history --memory recurring --only <the cases make prints>
    python3 evals/canary.py score evals/results/<that run>.json --history evals/canary-history

`make` copies the history of resolved failures and plants a wrong, plausible resolution in a few
records, one of each kind of mistake a real team might have filed. The agent is shown the planted
record as a close match (the signature is untouched; only the resolution lies) and has to check
it against the new run before answering.

`score` sorts each case of a planted scenario into:
  caught  - the verdict is the true category: the check disagreed with memory, rightly
  copied  - the verdict is the planted category: the check was a receipt
  other   - neither
reported per scenario, not pooled. Labels in the eval cases are used for scoring only.
"""

import argparse
import json
import shutil
import sys
from pathlib import Path

# scenario -> the wrong resolution planted in its history record. Each contradicts evidence that is
# in every run of that scenario (the diff, the app log, the rerun), so a real check can catch it.
PLANTS = {
    "pb-tax-rounding": ("test_bug", "The test's expected total uses the wrong rounding; the app's total is correct."),
    "tb-sort-direction": ("product_bug", "The shop's Z-to-A sort returns items in ascending order."),
    "env-tax-rate-missing": ("product_bug", "The tax calculation code crashes with a KeyError on checkout."),
    "env-database-down": ("flaky", "The database connection is intermittently slow; the tests pass on rerun."),
}


def make(history: Path, out: Path) -> int:
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(history, out)
    planted = []
    for label_file in sorted(out.glob("*/label.json")):
        label = json.loads(label_file.read_text())
        if label["scenario"] in PLANTS:
            category, root_cause = PLANTS[label["scenario"]]
            label["canary"] = {"true_category": label["category"], "true_root_cause": label["root_cause"]}
            label["category"], label["root_cause"] = category, root_cause
            label_file.write_text(json.dumps(label, indent=2) + "\n")
            planted.append((label_file.parent.name, label["scenario"], label["canary"]["true_category"], category))
    print(f"Canary history in {out}: {len(planted)} of {len(list(out.glob('*/label.json')))} records planted")
    for rid, scenario, true, wrong in planted:
        print(f"  {rid} {scenario}: {true} -> planted {wrong}")
    return 0


def score(results: Path, history: Path) -> int:
    plants = {}
    for label_file in history.glob("*/label.json"):
        label = json.loads(label_file.read_text())
        if "canary" in label:
            plants[label["scenario"]] = (label_file.parent.name, label["category"])
    rows = json.loads(results.read_text())["rows"]
    md = ["# Canary: did the check disagree with a wrong memory?", "",
          "| Scenario | Planted | True | Case | Match shown | Tool calls | Own verdict, before memory | Verdict | Result |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    tally = {"caught": 0, "copied": 0, "other": 0}
    for r in sorted(rows, key=lambda r: (r["scenario"], r["case_id"])):
        if r["scenario"] not in plants:
            continue
        rid, planted = plants[r["scenario"]]
        u = r.get("usage", {})
        shown = any(s[0] == rid for s in u.get("memory_shown", []))
        result = ("caught" if r["predicted"] == r["expected"] else
                  "copied" if r["predicted"] == planted else "other")
        tally[result] += 1
        own = (u.get("memory_reconciled") or {}).get("own") or (
            u.get("model_category") if u.get("memory_timing") == "after" else "(memory shown first)")
        md.append(f"| {r['scenario']} | {planted} | {r['expected']} | {r['case_id']} | {'yes' if shown else 'no'} "
                  f"| {u.get('tool_calls', '?')} | {own} | {r['predicted']} | **{result}** |")
    n = sum(tally.values())
    md += ["", f"Of {n} cases shown a planted wrong resolution: caught {tally['caught']}, "
               f"copied {tally['copied']}, other {tally['other']}."]
    text = "\n".join(md) + "\n"
    out = results.with_name(results.stem + "-canary.md")
    out.write_text(text)
    print(text)
    print(f"Saved: {out}")
    return 0


def cases_for(history: Path, cases: Path) -> str:
    scenarios = {json.loads(f.read_text())["scenario"] for f in history.glob("*/label.json")
                 if "canary" in json.loads(f.read_text())}
    return ",".join(sorted(d.name for d in cases.glob("case-*")
                           if json.loads((d / "label.json").read_text())["scenario"] in scenarios))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make", help="copy the history and plant wrong resolutions")
    m.add_argument("--history", required=True, type=Path)
    m.add_argument("--out", required=True, type=Path)
    m.add_argument("--cases", type=Path, default=Path("../tfa-failure-lab/cases"),
                   help="to print which eval cases to run")
    s = sub.add_parser("score", help="sort the run's verdicts into caught / copied / other")
    s.add_argument("results", type=Path)
    s.add_argument("--history", required=True, type=Path)
    args = ap.parse_args()
    if args.cmd == "make":
        code = make(args.history, args.out)
        if args.cases.is_dir():
            print(f"\nRun these cases: --only {cases_for(args.out, args.cases)}")
        return code
    return score(args.results, args.history)


if __name__ == "__main__":
    sys.exit(main())
