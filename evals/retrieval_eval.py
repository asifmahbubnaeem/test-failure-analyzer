#!/usr/bin/env python3
"""Score a retriever without the model: does each eval case find its scenario's history run?

    python3 evals/retrieval_eval.py --cases ../tfa-failure-lab/cases --history ../tfa-failure-lab/history

Recurring mode: every eval case has one matching history run (same scenario). Reported: hit@1,
hit@3 and mean reciprocal rank (1 for first place, 1/2 for second, ...).
New-failure mode: the case's own scenario is left out, so every match is wrong. Reported: the
best score each case still gets, which a "show only matches above X" threshold must stay above.
Takes seconds; uses labels only to score, never to search.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tfa import history  # noqa: E402
from tfa.case import load  # noqa: E402
from tfa.retrieve import KeywordRetriever  # noqa: E402
from tfa.signature import extract  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cases", required=True)
    ap.add_argument("--history", required=True)
    ap.add_argument("--threshold", type=float, default=0.6, help="matches below this are not shown to the agent")
    args = ap.parse_args()

    records = history.build(Path(args.history))
    retriever = KeywordRetriever(records)
    rows = []
    for case_dir in sorted(Path(args.cases).glob("case-*")):
        scenario = json.loads((case_dir / "label.json").read_text())["scenario"]
        sig = extract(load(case_dir))
        ranked = retriever.search(sig, k=len(records))
        rank = next((i for i, m in enumerate(ranked, 1) if m.record.scenario == scenario), None)
        true_score = ranked[rank - 1].score if rank else 0.0
        novel = retriever.search(sig, k=1, exclude_scenario=scenario)
        rows.append({
            "case_id": case_dir.name, "scenario": scenario, "rank": rank, "true_score": round(true_score, 3),
            "top_other_scenario": ranked[0].record.scenario if rank != 1 else (ranked[1].record.scenario if len(ranked) > 1 else None),
            "best_wrong_score": round(novel[0].score, 3) if novel else 0.0,
        })

    n = len(rows)
    hit1 = sum(r["rank"] == 1 for r in rows) / n
    hit3 = sum(r["rank"] is not None and r["rank"] <= 3 for r in rows) / n
    mrr = sum(1 / r["rank"] for r in rows if r["rank"]) / n
    lowest_true = min(r["true_score"] for r in rows)
    highest_wrong = max(r["best_wrong_score"] for r in rows)
    print(f"# Retrieval: {retriever.name}, {n} eval cases, {len(records)} history records\n")
    print(f"- Recurring: hit@1 {hit1:.0%}, hit@3 {hit3:.0%}, MRR {mrr:.2f}")
    print(f"- Lowest score of a true match: {lowest_true:.2f}; highest score of a wrong match: {highest_wrong:.2f}")
    print("  (a threshold between them would show every true match and no wrong one)\n" if lowest_true > highest_wrong
          else "  (they overlap: no threshold separates true from wrong matches)\n")
    shown_true = sum(r["true_score"] >= args.threshold for r in rows)
    shown_wrong = sum(r["best_wrong_score"] >= args.threshold for r in rows)
    print(f"- At threshold {args.threshold}: true match shown for {shown_true} of {n} cases; "
          f"a wrong match shown for {shown_wrong} of {n}\n")
    print("| Case | Scenario | Rank of true match | Its score | Best wrong score |")
    print("| --- | --- | --- | --- | --- |")
    for r in rows:
        print(f"| {r['case_id']} | {r['scenario']} | {r['rank']} | {r['true_score']:.2f} | {r['best_wrong_score']:.2f} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
