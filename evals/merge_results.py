#!/usr/bin/env python3
"""Merge the results of a run split into parts (run_eval.py --only ...) into one report.

    python3 evals/merge_results.py evals/results/A-agent-memory-new.json evals/results/B-agent-memory-new.json ...

The parts must use the same predictor and model, and no case may appear twice. Writes
<first part's name>-merged.json and .md next to the parts, with the same summary a single run
would have. Traces stay in each part's own -traces folder.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from run_eval import report  # noqa: E402


def main(paths: list[str]) -> int:
    if len(paths) < 2:
        print(__doc__, file=sys.stderr)
        return 1
    parts = [json.loads(Path(p).read_text()) for p in paths]
    labels = {(p["summary"]["predictor"], p["summary"]["model"]) for p in parts}
    if len(labels) > 1:
        print(f"Parts come from different runs: {sorted(labels)}", file=sys.stderr)
        return 1
    rows, seen = [], set()
    for p in parts:
        for r in p["rows"]:
            if r["case_id"] in seen:
                print(f"{r['case_id']} appears in more than one part", file=sys.stderr)
                return 1
            seen.add(r["case_id"])
            rows.append(r)
    rows.sort(key=lambda r: r["case_id"])
    first = parts[0]["summary"]
    summary, md = report(rows, first["predictor"], first["model"], first.get("memory_threshold"),
                         round(sum(p["summary"]["seconds_total"] for p in parts), 1))
    summary["parts"] = [Path(p).name for p in paths]
    out = Path(paths[0]).with_name(Path(paths[0]).stem + "-merged")
    out.with_suffix(".json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=2) + "\n")
    out.with_suffix(".md").write_text(md + f"\nMerged from {len(parts)} parts: {', '.join(summary['parts'])}\n")
    print(md)
    print(f"Saved: {out}.json and .md")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
