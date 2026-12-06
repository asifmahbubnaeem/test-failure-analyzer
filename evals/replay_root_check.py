#!/usr/bin/env python3
"""Replay the root-cause check on verdicts already recorded, without rerunning the agent.

    python3 evals/replay_root_check.py --cases ../tfa-failure-lab/cases evals/results/A.json [B.json ...]

For each recorded verdict: ask which category its root cause alone describes (one short call),
and flag it for review when that disagrees on product_bug vs test_bug. Reports how many flagged
verdicts were wrong, how many wrong ones were flagged, and, for comparison, what using the answer
as an override would have done (it was first built that way; this replay is why it is a flag).
One call per case: minutes, not hours.
"""

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tfa import guardrails  # noqa: E402
from tfa.llm import Ollama  # noqa: E402
from tfa.schema import validate  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("results", nargs="+", help="result .json files from run_eval.py or merge_results.py")
    ap.add_argument("--cases", help="unused; kept so earlier commands still work")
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
            final = validate(r["verdict"])
            if final.root_cause not in cache:
                cache[final.root_cause], _ = guardrails.root_cause_category(final, client)
                print(f"  {r['case_id']}: root cause reads as {cache[final.root_cause]}", flush=True)
            rc = cache[final.root_cause]
            ok = r["predicted"] == r["expected"]
            before += ok
            flag = guardrails.needs_review(final, rc)
            overridden = rc if flag else final.category
            after += overridden == r["expected"]
            if flag:
                changed.append((r, final, rc, ok, overridden == r["expected"]))
        n = len(rows)
        wrong = n - before
        caught = sum(1 for *_, ok, _o in changed if not ok)
        md += [f"## {data['summary']['predictor']}: {Path(path).name}", "",
               f"- Accuracy: {before}/{n} ({before / n:.0%})",
               f"- Flagged for review: {len(changed)}; of those, wrong: {caught}; wrong verdicts flagged: "
               f"{caught} of {wrong}",
               f"- Had the flag overridden the verdict instead: {after}/{n} ({after / n:.0%})", ""]
        if changed:
            md += ["| Case | Expected | Verdict | Root cause reads as | Verdict right? | Override would be |",
                   "| --- | --- | --- | --- | --- | --- |"]
            for r, final, rc, ok, o_ok in changed:
                md.append(f"| {r['case_id']} | {r['expected']} | {final.category} | {rc} | {'yes' if ok else 'no'} "
                          f"| {'right' if o_ok else 'wrong'} |")
        else:
            md.append("No verdict flagged.")
        md.append("")
    md.append(f"{len(cache)} root-cause questions in {time.time() - t0:.0f} s.")
    out = Path(__file__).resolve().parent / "results" / f"{time.strftime('%Y%m%d-%H%M%S')}-replay-root-check.md"
    out.write_text("\n".join(md) + "\n")
    print("\n" + "\n".join(md))
    print(f"Saved: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
