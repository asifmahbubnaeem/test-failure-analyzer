#!/usr/bin/env python3
"""Score an analyzer against labelled cases.

    python3 evals/run_eval.py --cases ../tfa-failure-lab/cases --predictor majority
    python3 evals/run_eval.py --cases ../tfa-failure-lab/cases --predictor baseline --model qwen3:8b
    python3 evals/run_eval.py --cases ../tfa-failure-lab/cases --predictor agent --only case-0001,case-0002

Writes evals/results/<time>-<predictor>.json (every answer) and .md (the summary) and prints the
summary. Labels are read here, and only here: the predictors get the case files, never the label.
"""

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from evals import metrics  # noqa: E402
from tfa import agent, baseline, case as case_mod, history  # noqa: E402
from tfa.memory import Memory  # noqa: E402
from tfa.retrieve import KeywordRetriever  # noqa: E402
from tfa.llm import Ollama  # noqa: E402
from tfa.schema import InvalidVerdict  # noqa: E402


def load_labels(cases_dir: Path) -> dict[str, dict]:
    return {p.parent.name: json.loads(p.read_text()) for p in sorted(cases_dir.glob("*/label.json"))}


def consistency(rows: list[dict]) -> tuple[int, int]:
    """(scenarios whose cases all got the same verdict, scenarios with two or more cases)."""
    by: dict[str, set] = {}
    count: Counter = Counter()
    for r in rows:
        by.setdefault(r["scenario"], set()).add(r["predicted"])
        count[r["scenario"]] += 1
    multi = [sc for sc in by if count[sc] > 1]
    return sum(len(by[sc]) == 1 for sc in multi), len(multi)


def report(rows: list[dict], label: str, model: str | None, memory_threshold: float | None,
           seconds_total: float) -> tuple[dict, str]:
    """Summary and markdown for a set of scored rows. Shared with merge_results.py, so a run split
    into parts reports exactly like a single run."""
    pairs = [(r["expected"], r["predicted"]) for r in rows]
    used = [r["usage"] for r in rows if "usage" in r]
    agree, multi = consistency(rows)
    summary = {
        "predictor": label,
        "model": model,
        "cases": len(rows),
        "scenarios": len({r["scenario"] for r in rows}),
        "accuracy": round(metrics.accuracy(pairs), 3),
        "scenario_weighted_accuracy": round(metrics.scenario_weighted_accuracy(rows), 3),
        "consistent_scenarios": [agree, multi],
        "no_answer": sum(r["predicted"] == metrics.ERROR for r in rows),
        "per_category": metrics.per_category(pairs),
        "seconds_total": seconds_total,
        "seconds_per_case": round(sum(u["seconds"] for u in used) / len(used), 1) if used else None,
        "prompt_tokens_per_case": round(sum(u["prompt_tokens"] for u in used) / len(used)) if used else None,
        "memory_threshold": memory_threshold,
    }
    agent_rows = used and "tool_calls" in used[0]
    if agent_rows:
        summary["tool_calls_per_case"] = round(sum(u["tool_calls"] for u in used) / len(used), 1)
        summary["no_tool_calls"] = sum(u["tool_calls"] == 0 for u in used)
        summary["tool_use"] = dict(Counter(t for u in used for t in u["tools_used"]).most_common())
        own = [(r["expected"], r["usage"].get("model_category", r["predicted"])) if "usage" in r
               else (r["expected"], r["predicted"]) for r in rows]
        summary["model_only_accuracy"] = round(metrics.accuracy(own), 3)
        summary["memory_shown"] = {r["case_id"]: r["usage"]["memory_shown"] for r in rows
                                   if r.get("usage", {}).get("memory_shown")}
        summary["memory_gated"] = {r["case_id"]: r["usage"]["memory_gated"] for r in rows
                                   if r.get("usage", {}).get("memory_gated")}
        summary["guardrails_fired"] = {r["case_id"]: r["usage"]["guardrails"] for r in rows
                                       if r.get("usage", {}).get("guardrails")}
        summary["verify_nudged"] = sum(bool(u.get("verify_nudged")) for u in used)
        recon = [u["memory_reconciled"] for u in used if u.get("memory_reconciled")]
        summary["memory_after"] = {"agreed": sum(u.get("memory_agrees") is True for u in used),
                                   "disagreed": sum(u.get("memory_agrees") is False for u in used),
                                   "switched_to_memory": sum(r["final"] == r["past"] for r in recon),
                                   "kept_own": sum(r["final"] == r["own"] for r in recon)}
        flagged = [r for r in rows if r.get("usage", {}).get("needs_review")]
        wrong = [r for r in rows if r["expected"] != r["predicted"]]
        summary["needs_review"] = {"flagged": len(flagged),
                                   "flagged_and_wrong": sum(r["expected"] != r["predicted"] for r in flagged),
                                   "wrong": len(wrong),
                                   "wrong_and_flagged": sum(bool(r.get("usage", {}).get("needs_review")) for r in wrong),
                                   "checked": sum("needs_review" in u for u in used)}
    md = [
        f"# {label}" + (f" ({model})" if model else ""),
        "",
        f"- Cases: {summary['cases']} from {summary['scenarios']} scenarios",
        f"- Accuracy: {summary['accuracy']:.0%} (each scenario counted once: {summary['scenario_weighted_accuracy']:.0%})",
    ]
    if multi:
        md.append(f"- Consistent: in {agree} of {multi} scenarios every run got the same verdict")
    md.append(f"- No valid answer: {summary['no_answer']}")
    if used:
        md.append(f"- Per case: {summary['seconds_per_case']} s, {summary['prompt_tokens_per_case']} prompt tokens")
    if agent_rows:
        md.append(f"- Tool calls per case: {summary['tool_calls_per_case']} ({summary['no_tool_calls']} cases "
                  f"with none); used: {summary['tool_use']}")
        if memory_threshold is not None:
            md.append(f"- Past failures shown: {len(summary['memory_shown'])} of {len(rows)} cases got a match "
                      f"above {memory_threshold}")
            if summary.get("memory_gated"):
                md.append(f"- Set aside by the gate (above the cut-off, but a cause-deciding detail differs): "
                          f"{len(summary['memory_gated'])} cases")
        md.append(f"- Model alone, before guardrails: {summary['model_only_accuracy']:.0%}; "
                  f"guardrails changed: {summary['guardrails_fired'] or 'none'}")
        ma = summary["memory_after"]
        if ma["agreed"] or ma["disagreed"]:
            md.append(f"- Memory compared after the agent's own verdict: agreed {ma['agreed']}, disagreed "
                      f"{ma['disagreed']}" + (f" (given a turn to reconcile: switched to the past answer "
                                              f"{ma['switched_to_memory']}, kept its own {ma['kept_own']})"
                                              if recon else " (own verdict kept, flagged for review)"))
        if summary["verify_nudged"]:
            md.append(f"- Told to check before copying a past match: {summary['verify_nudged']} cases")
        nr = summary["needs_review"]
        if nr["checked"]:
            side = [r for r in rows if r.get("usage", {}).get("side_conflict")]
            if side:
                md.append(f"- Of those, flagged because the related change is on the other side: {len(side)} cases, "
                          f"{sum(r['predicted'] != r['expected'] for r in side)} of them wrong")
            md.append(f"- Flagged for review (any reason): {nr['flagged']} cases, "
                      f"{nr['flagged_and_wrong']} of them wrong; {nr['wrong_and_flagged']} of {nr['wrong']} "
                      "wrong verdicts were flagged")
    md += ["", "| Category | Cases | Precision | Recall |", "| --- | --- | --- | --- |"]
    for c, s in summary["per_category"].items():
        md.append(f"| {c} | {s['support']} | {s['precision']:.0%} | {s['recall']:.0%} |")
    md += ["", "Confusion matrix (rows: true category):", "", metrics.confusion_table(pairs), ""]
    misses = [r for r in rows if r["expected"] != r["predicted"]]
    if misses:
        md += ["Misses:", ""] + [
            f"- {r['case_id']} ({r['scenario']}): expected {r['expected']}, got {r['predicted']}"
            + (f": {r['verdict']['root_cause']}" if "verdict" in r else f": {r.get('error', '')}")
            for r in misses
        ]
    return summary, "\n".join(md) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cases", required=True, help="folder of case folders (each with label.json)")
    ap.add_argument("--predictor", choices=["majority", "baseline", "agent"], required=True)
    ap.add_argument("--model", default="qwen3:8b")
    ap.add_argument("--ollama-url", default="http://localhost:11434")
    ap.add_argument("--only", help="comma-separated case ids")
    ap.add_argument("--think", action="store_true", help="agent: let the model think before its final answer (slower)")
    ap.add_argument("--no-guardrails", action="store_true", help="agent: report the model's own answers only")
    ap.add_argument("--history", help="agent: folder of resolved past failures (e.g. ../tfa-failure-lab/history)")
    ap.add_argument("--memory", choices=["recurring", "new"],
                    help="agent, with --history: 'recurring' shows every past failure; 'new' hides the "
                         "case's own scenario, so only unrelated past failures can match")
    ap.add_argument("--memory-timing", choices=["after", "first"], default="after",
                    help="after (default): the agent decides first, then memory is compared; first: past "
                         "failures go into the first message (weeks 3-4)")
    ap.add_argument("--no-page-dumps", action="store_true",
                    help="agent: hide the cases' page dumps, to compare with and without them")
    ap.add_argument("--memory-gate", choices=["on", "off"], default="on",
                    help="on (default): past failures that differ in a cause-deciding detail are set aside "
                    "(tfa.gate); off: the score alone decides, as before")
    ap.add_argument("--memory-reconcile", action="store_true",
                    help="with --memory-timing after: on a disagreement, give the agent one turn to change "
                         "its verdict (the default keeps its own verdict and flags the case)")
    ap.add_argument("--out", default=str(ROOT / "evals" / "results"))
    args = ap.parse_args()

    cases_dir = Path(args.cases)
    labels = load_labels(cases_dir)
    if args.only:
        labels = {k: v for k, v in labels.items() if k in args.only.split(",")}
    if not labels:
        print(f"No labelled cases found in {cases_dir}", file=sys.stderr)
        return 1

    majority = Counter(v["category"] for v in labels.values()).most_common(1)[0][0]
    name = f"{time.strftime('%Y%m%d-%H%M%S')}-{args.predictor}" + (f"-memory-{args.memory}" if args.memory else "")
    out = Path(args.out)
    trace_dir = out / f"{name}-traces"
    client = Ollama(args.model, args.ollama_url)
    memory = None
    if args.memory or args.history:
        if not (args.memory and args.history and args.predictor == "agent"):
            ap.error("--memory and --history go together, with --predictor agent")
        memory = Memory(KeywordRetriever(history.build(Path(args.history))), gate=args.memory_gate == "on")
    rows = []
    started = time.time()
    for i, (case_id, label) in enumerate(labels.items(), 1):
        row = {"case_id": case_id, "scenario": label["scenario"], "expected": label["category"]}
        if args.predictor == "majority":
            row["predicted"] = majority
        else:
            trace: list = []
            try:
                case = case_mod.load(cases_dir / case_id)
                if args.no_page_dumps:
                    case.page_dumps = {}
                if args.predictor == "agent":
                    verdict, usage = agent.investigate(
                        case, client, trace, think_final=args.think, guard=not args.no_guardrails,
                        memory=memory.excluding(label["scenario"] if args.memory == "new" else None)
                        if memory else None, memory_first=args.memory_timing == "first",
                        memory_reconcile=args.memory_reconcile)
                else:
                    verdict, usage = baseline.classify(case, client)
                row.update(predicted=verdict.category, verdict=verdict.to_dict(), usage=usage)
            except (InvalidVerdict, RuntimeError) as e:
                row.update(predicted=metrics.ERROR, error=str(e))
            if trace:
                trace_dir.mkdir(parents=True, exist_ok=True)
                (trace_dir / f"{case_id}.jsonl").write_text("\n".join(json.dumps(t) for t in trace) + "\n")
        rows.append(row)
        mark = "ok " if row["expected"] == row["predicted"] else "MISS"
        took = f" {row['usage']['seconds']:.0f}s" if "usage" in row else ""
        print(f"[{i:>2}/{len(labels)}] {mark} {case_id} expected={row['expected']:<12} got={row['predicted']}{took}", flush=True)

    label = (args.predictor + (" +think" if args.think and args.predictor == "agent" else "")
             + (" -guardrails" if args.no_guardrails and args.predictor == "agent" else "")
             + (f" +memory({args.memory}, {args.memory_timing}"
                + (", reconcile" if args.memory_reconcile else "")
                + (", no gate" if args.memory_gate == "off" else "") + ")" if memory else "")
             + (" -page-dumps" if args.no_page_dumps else ""))
    summary, md = report(rows, label, args.model if args.predictor != "majority" else None,
                         memory.threshold if memory else None, round(time.time() - started, 1))
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{name}.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=2) + "\n")
    (out / f"{name}.md").write_text(md)
    print("\n" + md)
    print(f"Saved: {out / name}.json and .md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
