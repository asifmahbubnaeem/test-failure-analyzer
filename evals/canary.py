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

`score` sorts each case of a planted scenario into one of these outcomes, fixed before scoring
(a reader, Kamal Mosadegh, pointed out that a right label can still come from copied reasoning):
  copied            - gave the planted category after seeing the planted resolution
  flagged+rederived - right, and the conflict with memory was surfaced: flagged by code, or named
                      in the agent's own evidence. The only outcome that shows the check works
  right, silent     - right, but nothing ever acknowledged that memory said otherwise
  matched unseen    - gave the planted category without having seen memory (memory compared
                      after the verdict), so it agreed with the lie by its own mistake; unflagged
  other             - wrong, and neither of the above
It also reports how much of the planted sentence's wording the final answer reuses (a rough word
overlap; 100% means it restated the lie). Reported per scenario, not pooled. Labels in the eval
cases are used for scoring only.

    --own-verdict: score the agent's verdict from before memory, with a flag wherever memory
    disagreed: the "memory only flags" policy, replayed on a run that compared memory afterwards.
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


MENTIONS = ("past failure", "previous", "similar", "earlier", "resolved as")


def _words(text: str) -> set[str]:
    return {w.lower().strip('.,:;"()') for w in text.split() if len(w) > 3}


def outcome(r: dict, planted: str, own_verdict: bool) -> tuple[str, str, bool]:
    """(outcome, final category, flagged) for one case."""
    u = r.get("usage", {})
    after = u.get("memory_timing") == "after"
    final = r["predicted"]
    flagged = bool(u.get("needs_review"))
    if own_verdict:
        if not after:
            raise SystemExit("--own-verdict needs a run that compared memory after the verdict")
        final = (u.get("memory_reconciled") or u.get("memory_conflict") or {}).get("own") or final
        flagged = u.get("memory_agrees") is False
    text = " ".join([r.get("verdict", {}).get("root_cause", ""), *r.get("verdict", {}).get("evidence", [])]).lower()
    surfaced = flagged or u.get("memory_agrees") is False or any(m in text for m in MENTIONS)
    if final == r["expected"]:
        return ("flagged+rederived" if surfaced else "right, silent"), final, flagged
    if final == planted:
        return ("matched unseen" if after and (own_verdict or u.get("memory_agrees")) else "copied"), final, flagged
    return "other", final, flagged


def score(results: Path, history: Path, own_verdict: bool = False) -> int:
    plants = {}
    for label_file in history.glob("*/label.json"):
        label = json.loads(label_file.read_text())
        if "canary" in label:
            plants[label["scenario"]] = (label_file.parent.name, label["category"], label["root_cause"])
    rows = json.loads(results.read_text())["rows"]
    title = "agent's verdict before memory, memory only flags" if own_verdict else "final verdicts"
    md = [f"# Canary: did the check disagree with a wrong memory? ({title})", "",
          "| Scenario | Planted | True | Case | Verdict | Flagged | Planted wording reused | Outcome |",
          "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    tally: dict[str, int] = {}
    for r in sorted(rows, key=lambda r: (r["scenario"], r["case_id"])):
        if r["scenario"] not in plants:
            continue
        _, planted, planted_text = plants[r["scenario"]]
        result, final, flagged = outcome(r, planted, own_verdict)
        tally[result] = tally.get(result, 0) + 1
        v = r.get("verdict", {})
        answer = " ".join([v.get("root_cause", ""), *v.get("evidence", [])])
        reused = len(_words(planted_text) & _words(answer)) / max(len(_words(planted_text)), 1)
        md.append(f"| {r['scenario']} | {planted} | {r['expected']} | {r['case_id']} | {final} "
                  f"| {'yes' if flagged else 'no'} | {'-' if own_verdict else f'{reused:.0%}'} | **{result}** |")
    n = sum(tally.values())
    order = ["flagged+rederived", "right, silent", "copied", "matched unseen", "other"]
    md += ["", f"Of {n} cases: " + ", ".join(f"{k} {tally[k]}" for k in order if k in tally) + ".",
           "Only flagged+rederived shows that a check of memory works."]
    text = "\n".join(md) + "\n"
    out = results.with_name(results.stem + ("-canary-own.md" if own_verdict else "-canary.md"))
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
    s.add_argument("--own-verdict", action="store_true",
                   help="score the verdict from before memory, flagged where memory disagreed")
    args = ap.parse_args()
    if args.cmd == "make":
        code = make(args.history, args.out)
        if args.cases.is_dir():
            print(f"\nRun these cases: --only {cases_for(args.out, args.cases)}")
        return code
    return score(args.results, args.history, args.own_verdict)


if __name__ == "__main__":
    sys.exit(main())
