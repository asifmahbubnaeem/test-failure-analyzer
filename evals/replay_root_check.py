#!/usr/bin/env python3
"""Replay the root-cause check on verdicts already recorded, without rerunning the agent.

    python3 evals/replay_root_check.py --cases ../tfa-failure-lab/cases evals/results/A.json [B.json ...]

For each recorded verdict: take the model's own category and root cause, ask the root-cause
question (one short call), apply the root-cause rule, then the rerun rule, and compare with the
label. Reports accuracy before and after, and every case the check changed, right or wrong.
One call per case: minutes, not hours. It measures the check alone; a full run also measures how
the other week 4 change (verify before copying) alters what the agent does.
"""

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tfa import guardrails  # noqa: E402
from tfa.case import load  # noqa: E402
from tfa.llm import Ollama  # noqa: E402
from tfa.schema import validate  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("results", nargs="+", help="result .json files from run_eval.py or merge_results.py")
    ap.add_argument("--cases", required=True)
    ap.add_argument("--model", default="qwen3:8b")
    ap.add_argument("--ollama-url", default="http://localhost:11434")
    args = ap.parse_args()

    client = Ollama(args.model, args.ollama_url)
    cache: dict[str, str | None] = {}
    md = ["# Replay: root-cause check on recorded verdicts", ""]
    t0 = time.time()
    for path in args.results:
        data = json.loads(Path(path).read_text())
        rows = [r for r in data["rows"] if "verdict" in r]
        before = after = 0
        changed = []
        for r in rows:
            own = validate({**r["verdict"], "category": r["usage"].get("model_category", r["predicted"])})
            if own.root_cause not in cache:
                cache[own.root_cause], _ = guardrails.root_cause_category(own, client)
                print(f"  {r['case_id']}: root cause reads as {cache[own.root_cause]}", flush=True)
            v, fired = guardrails.apply_root_cause(own, cache[own.root_cause])
            v, _ = guardrails.apply(load(Path(args.cases) / r["case_id"]), v)
            before += r["predicted"] == r["expected"]
            after += v.category == r["expected"]
            if fired:
                changed.append((r, own, v))
        n = len(rows)
        md += [f"## {data['summary']['predictor']}: {Path(path).name}", "",
               f"- Accuracy with the week 3 guardrails: {before}/{n} ({before / n:.0%})",
               f"- With the root-cause check added: {after}/{n} ({after / n:.0%})", ""]
        if changed:
            md += ["| Case | Expected | Model said | Root cause reads as | Now | Effect |",
                   "| --- | --- | --- | --- | --- | --- |"]
            for r, own, v in changed:
                effect = ("fixed" if v.category == r["expected"] else
                          "broke" if r["predicted"] == r["expected"] else "still wrong")
                md.append(f"| {r['case_id']} | {r['expected']} | {own.category} | {cache[own.root_cause]} "
                          f"| {v.category} | {effect} |")
        else:
            md.append("The check changed no verdict.")
        md.append("")
    md.append(f"{len(cache)} root-cause questions in {time.time() - t0:.0f} s.")
    out = Path(__file__).resolve().parent / "results" / f"{time.strftime('%Y%m%d-%H%M%S')}-replay-root-check.md"
    out.write_text("\n".join(md) + "\n")
    print("\n" + "\n".join(md))
    print(f"Saved: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
