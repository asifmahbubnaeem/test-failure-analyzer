#!/usr/bin/env python3
"""Score retrievers without the chat model: does each eval case find its scenario's history run?

    python3 evals/retrieval_eval.py --cases ../tfa-failure-lab/cases --history ../tfa-failure-lab/history
    python3 evals/retrieval_eval.py ... --retrievers keyword,embedding,hybrid   # needs Ollama + nomic-embed-text

Recurring mode: every eval case has one matching history run (same scenario). Reported: hit@1,
hit@3 and mean reciprocal rank (MRR: 1 for first place, 1/2 for second, ...).
New-failure mode: the case's own scenario is left out, so every match is wrong. Reported: the best
wrong score any case gets. A cut-off just above it shows no wrong match; the report says how many
true matches still clear it. Scores of different retrievers are on different scales, so each gets
its own cut-off. Uses labels only to score, never to search.
"""

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tfa import history  # noqa: E402
from tfa.case import load  # noqa: E402
from tfa.llm import Ollama  # noqa: E402
from tfa.retrieve import EmbeddingRetriever, HybridRetriever, KeywordRetriever  # noqa: E402
from tfa.signature import extract  # noqa: E402


def score(retriever, cases: list[tuple[str, str, object]], n_records: int) -> tuple[dict, list[dict]]:
    rows, t0 = [], time.time()
    for case_id, scenario, sig in cases:
        ranked = retriever.search(sig, k=n_records)
        rank = next((i for i, m in enumerate(ranked, 1) if m.record.scenario == scenario), None)
        wrong = [m.score for m in ranked if m.record.scenario != scenario]
        rows.append({"case_id": case_id, "scenario": scenario, "rank": rank,
                     "true_score": round(ranked[rank - 1].score, 3) if rank else 0.0,
                     "best_wrong_score": round(max(wrong), 3) if wrong else 0.0})
    n = len(rows)
    highest_wrong = max(r["best_wrong_score"] for r in rows)
    summary = {
        "retriever": retriever.name,
        "hit@1": sum(r["rank"] == 1 for r in rows) / n,
        "hit@3": sum(r["rank"] is not None and r["rank"] <= 3 for r in rows) / n,
        "mrr": sum(1 / r["rank"] for r in rows if r["rank"]) / n,
        "lowest_true": min(r["true_score"] for r in rows),
        "highest_wrong": highest_wrong,
        "shown_with_no_wrong": sum(r["true_score"] > highest_wrong for r in rows),
        "seconds": round(time.time() - t0, 2),
    }
    return summary, rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cases", required=True)
    ap.add_argument("--history", required=True)
    ap.add_argument("--retrievers", default="keyword", help="comma-separated: keyword, embedding, hybrid")
    ap.add_argument("--embed-model", default="nomic-embed-text")
    ap.add_argument("--ollama-url", default="http://localhost:11434")
    ap.add_argument("--detail", action="store_true", help="per-case table for each retriever")
    args = ap.parse_args()

    records = history.build(Path(args.history))
    cases = []
    for case_dir in sorted(Path(args.cases).glob("case-*")):
        scenario = json.loads((case_dir / "label.json").read_text())["scenario"]
        cases.append((case_dir.name, scenario, extract(load(case_dir))))

    wanted = args.retrievers.split(",")
    unknown = set(wanted) - {"keyword", "embedding", "hybrid"}
    if unknown:
        print(f"Unknown retriever(s): {', '.join(sorted(unknown))}", file=sys.stderr)
        return 1
    keyword = KeywordRetriever(records)
    embedding = None
    if {"embedding", "hybrid"} & set(wanted):
        try:
            embedding = EmbeddingRetriever(records, Ollama(url=args.ollama_url), args.embed_model)
        except RuntimeError as e:
            print(f"{e}\nIs Ollama running, and is {args.embed_model} pulled? (ollama pull {args.embed_model})",
                  file=sys.stderr)
            return 1
    built = {"keyword": keyword, "embedding": embedding,
             "hybrid": HybridRetriever(keyword, embedding) if embedding else None}

    results = [score(built[name], cases, len(records)) for name in wanted]
    print(f"# Retrieval: {len(cases)} eval cases, {len(records)} history records\n")
    print("| Retriever | Hit@1 | Hit@3 | MRR | Lowest true score | Highest wrong score "
          "| True matches shown, no wrong one | Seconds |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for s, _ in results:
        print(f"| {s['retriever']} | {s['hit@1']:.0%} | {s['hit@3']:.0%} | {s['mrr']:.2f} | {s['lowest_true']:.2f} "
              f"| {s['highest_wrong']:.2f} | {s['shown_with_no_wrong']} of {len(cases)} | {s['seconds']} |")
    print("\n\"True matches shown, no wrong one\": with the cut-off just above the highest wrong score.")
    if args.detail:
        for s, rows in results:
            print(f"\n## {s['retriever']}\n")
            print("| Case | Scenario | Rank of true match | Its score | Best wrong score |")
            print("| --- | --- | --- | --- | --- |")
            for r in rows:
                print(f"| {r['case_id']} | {r['scenario']} | {r['rank']} | {r['true_score']:.2f} "
                      f"| {r['best_wrong_score']:.2f} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
