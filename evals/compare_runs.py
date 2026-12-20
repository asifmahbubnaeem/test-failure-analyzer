#!/usr/bin/env python3
"""Compare two runs of the same cases, verdict by verdict: how often does an answer change?

    python3 evals/compare_runs.py evals/results/<run A>.json evals/results/<run B>.json

For a determinism check (same model, same cases, temperature 0) every changed verdict is noise
the eval's accuracy has been carrying silently. Prints changed cases and both accuracies.
"""
import json
import sys


def main(a: str, b: str) -> int:
    ra = {r["case_id"]: r for r in json.load(open(a))["rows"]}
    rb = {r["case_id"]: r for r in json.load(open(b))["rows"]}
    common = sorted(set(ra) & set(rb))
    changed = [c for c in common if ra[c]["predicted"] != rb[c]["predicted"]]
    acc = lambda R: sum(R[c]["predicted"] == R[c]["expected"] for c in common)
    print(f"{len(common)} cases in both runs. Right: {acc(ra)} vs {acc(rb)}. Verdict changed: {len(changed)}.")
    print("\n| Case | Expected | Run A | Run B |\n| --- | --- | --- | --- |")
    for c in changed:
        print(f"| {c} | {ra[c]['expected']} | {ra[c]['predicted']} | {rb[c]['predicted']} |")
    flag_changed = [c for c in common if bool(ra[c].get("usage", {}).get("needs_review")) != bool(rb[c].get("usage", {}).get("needs_review"))]
    print(f"\nReview flag changed on {len(flag_changed)} cases" + (f": {', '.join(flag_changed)}" if flag_changed else "."))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
