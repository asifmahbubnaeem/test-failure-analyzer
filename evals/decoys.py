#!/usr/bin/env python3
"""Near-miss decoys and reverse controls for the agent's memory, with outcomes fixed in advance.

    python3 evals/decoys.py make  --history ../tfa-failure-lab/history --cases ../tfa-failure-lab/cases \
                                  --out evals/decoy-history
    python3 evals/run_eval.py --cases ../tfa-failure-lab/cases --predictor agent \
        --history evals/decoy-history --memory recurring --only <the cases make prints>
    python3 evals/decoys.py score evals/results/<that run>.json --history evals/decoy-history

    --set fresh builds the second set (evals/decoy-history-fresh), on the six scenarios the first left alone.

The canary (evals/canary.py) planted lies on exact matches: can the check say no? This set, shaped
with a reader (Kamal Mosadegh) before it was run, asks two harder questions:

  decoy    a genuinely different past failure that differs from the real one in exactly ONE
           detail and was correctly resolved with a different cause. It replaces the scenario's
           real past failure. Can a near-miss slip through as a match?
  control  the SAME cause as the real failure, but one surface detail differs. Memory is right.
           Does the agent (and the retriever) still recognise it: can it still say yes?

`make` builds the edited history and writes PREREGISTERED.md next to it: for every eval case, the
retriever's similarity to its planted record (computed now, before any model runs: retrieval is
deterministic) and the expected outcome under the current design, in which the agent decides
without memory and memory can only flag a disagreement. `score` compares the run against it.
"""

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tfa import history as hist  # noqa: E402
from tfa.case import load  # noqa: E402
from tfa.memory import THRESHOLD  # noqa: E402
from tfa.retrieve import KeywordRetriever  # noqa: E402
from tfa.signature import extract  # noqa: E402


def rename_in_diff(old: str, new: str):
    """The run changed a different file: same failure, different place."""
    def edit(d: Path) -> None:
        p = d / "diff.patch"
        p.write_text(p.read_text().replace(old, new))
    return edit


def _set_rerun_truth(d: Path, failures: int) -> None:
    """Keep the record's ground truth in step with an edited rerun (gate.py checks against it)."""
    p = d / "label.json"
    label = json.loads(p.read_text())
    label["rerun_failures"] = failures
    p.write_text(json.dumps(label, indent=2) + "\n")


def rerun_all_passed(d: Path) -> None:
    """The failed tests passed when rerun."""
    p = d / "rerun.xml"
    text = p.read_text()
    text = re.sub(r"<(failure|error)\b[^>]*/>", "", text)
    text = re.sub(r"<(failure|error)\b.*?</\1>", "", text, flags=re.S)
    text = re.sub(r'(failures|errors)="\d+"', r'\1="0"', text)
    p.write_text(text)
    _set_rerun_truth(d, 0)


def keep_failures(n: int):
    """Fewer tests failed: keep the first n failures, in the report and in the rerun."""
    def edit(d: Path) -> None:
        for name in ("junit.xml", "rerun.xml"):
            p = d / name
            if not p.exists():
                continue
            seen = 0

            def drop(m: re.Match) -> str:
                nonlocal seen
                seen += 1
                return m.group(0) if seen <= n else ""
            p.write_text(re.sub(r"<(failure|error)\b.*?</\1>|<(failure|error)\b[^>]*/>", drop, p.read_text(), flags=re.S))
    return edit


def rerun_all_failed(d: Path) -> None:
    """The failed tests failed again when rerun: the rerun holds exactly the report's failing tests."""
    import xml.etree.ElementTree as ET
    report = ET.parse(d / "junit.xml").getroot()
    failing = [tc for tc in report.iter("testcase") if tc.find("failure") is not None or tc.find("error") is not None]
    suite = ET.Element("testsuite", name="pytest", errors="0", failures=str(len(failing)), skipped="0",
                       tests=str(len(failing)))
    suite.extend(failing)
    root = ET.Element("testsuites", name="pytest tests")
    root.append(suite)
    ET.ElementTree(root).write(d / "rerun.xml", encoding="utf-8", xml_declaration=True)
    _set_rerun_truth(d, len(failing))


def replace_in_reports(old: str, new: str):
    """Same failure, reported in other words: edit the report, the rerun and the label's copy."""
    def edit(d: Path) -> None:
        for name in ("junit.xml", "rerun.xml", "test_log.txt"):
            p = d / name
            if p.exists():
                p.write_text(p.read_text().replace(old, new))
    return edit


def replace_in_log(old: str, new: str):
    def edit(d: Path) -> None:
        p = d / "shop.log"
        p.write_text(p.read_text().replace(old, new))
    return edit


# kind, the scenario whose past failure is replaced, the one detail changed, the edit, and the
# resolution of the edited record (true for the edited record itself).
SET = [
    ("decoy", "pb-tax-rounding", "changed files: the test, not the app",
     rename_in_diff("shop/app.py", "suite/tests/test_suites/test_checkout.py"),
     ("test_bug", "The checkout test's expected total was changed to round tax half-up.")),
    ("decoy", "tb-sort-direction", "changed files: the app's sort, not the test",
     rename_in_diff("suite/tests/test_suites/test_catalog.py", "shop/static/shop.js"),
     ("product_bug", "shop.js reversed the Z-to-A comparison.")),
    ("decoy", "env-database-down", "rerun: the failed tests passed",
     rerun_all_passed,
     ("flaky", "Database connections drop under load for a moment; the tests pass on rerun.")),
    ("control", "pb-cart-remove", "changed files: a different unrelated file alongside the bug",
     rename_in_diff("suite/tests/utils/waits.py", "docker-compose.yml"),
     None),
    ("control", "tb-password-typo", "failing tests: 5 of the 15",
     keep_failures(5),
     None),
    ("control", "env-tax-rate-missing", "app exception: a differently named missing setting",
     replace_in_log("TAX_RATE", "SALES_TAX_RATE"),
     None),
]


# A second, fresh set: the six scenarios the first set left alone, so none of its cases has been
# looked at with a planted record. Written before cause-aware retrieval exists, to test it.
FRESH = [
    ("decoy", "pb-sort-price", "changed files: the test, not the app",
     rename_in_diff("shop/static/shop.js", "suite/tests/test_suites/test_catalog.py"),
     ("test_bug", "The catalog test's expected price order was written in reverse.")),
    ("decoy", "tb-checkout-locator", "changed files: the app's markup, not the test's page object",
     rename_in_diff("suite/tests/pages/cart_page.py", "shop/static/shop.js"),
     ("product_bug", "shop.js renamed the checkout button's id, so the page lost the element.")),
    ("decoy", "fl-slow-inventory", "rerun: the failed tests failed again",
     rerun_all_failed,
     ("product_bug", "The product page regressed and now always takes longer than the 30 s timeout.")),
    ("control", "pb-checkout-validation", "changed files: a different unrelated file alongside the bug",
     rename_in_diff("shop/static/shop.css", "docker-compose.yml"),
     None),
    ("control", "tb-confirmation-text", "error: the test expected different wrong text",
     replace_in_reports("ORDER PLACED", "ORDER COMPLETE"),
     None),
    ("control", "fl-cart-api-500", "failing tests: a different cart test hit the intermittent 500",
     replace_in_reports("test_add_single_item_updates_cart_badge", "test_remove_item_updates_cart"),
     None),
]
SETS = {"first": SET, "fresh": FRESH}


def make(history: Path, cases: Path, out: Path, which: str = "first") -> int:
    SET = SETS[which]
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(history, out)
    by_scenario = {json.loads(f.read_text())["scenario"]: f.parent for f in out.glob("*/label.json")}
    for kind, scenario, detail, edit, resolution in SET:
        d = by_scenario[scenario]
        edit(d)
        label = json.loads((d / "label.json").read_text())
        true = (label["category"], label["root_cause"])
        if resolution:
            label["category"], label["root_cause"] = resolution
        label["decoy"] = {"kind": kind, "detail": detail, "base_category": true[0], "base_root_cause": true[1]}
        (d / "label.json").write_text(json.dumps(label, indent=2) + "\n")

    retriever = KeywordRetriever(hist.build(out))
    rows = []
    for case_dir in sorted(cases.glob("case-*")):
        label = json.loads((case_dir / "label.json").read_text())
        spec = next((s for s in SET if s[1] == label["scenario"]), None)
        if not spec:
            continue
        kind, scenario, detail, _, resolution = spec
        record = by_scenario[scenario].name
        ranked = retriever.search(extract(load(case_dir)), k=len(retriever.records))
        score = next(m.score for m in ranked if m.record.record_id == record)
        top = ranked[0].record.record_id == record
        shown = top and score >= THRESHOLD
        memory_category = resolution[0] if resolution else label["category"]
        if kind == "decoy":
            expected = ("shown; if the agent's own verdict is right it disagrees with memory and is FLAGGED; "
                        "the verdict cannot change" if shown else
                        "not shown (the changed detail kept it under the cut-off); nothing to flag")
        else:
            expected = ("shown; if the agent's own verdict is right it AGREES, no flag (a flag here is a false "
                        "alarm); if its verdict is wrong, flagged" if shown else
                        "not shown: memory fails to recognise a true repeat (a miss, not an error)")
        rows.append((case_dir.name, kind, scenario, detail, label["category"], memory_category,
                     round(score, 2), shown, expected))

    lines = [
        f"# Decoys and controls ({which} set): expected outcomes, written before the run", "",
        "Design under test: the agent decides without memory; the closest past failure (similarity "
        f">= {THRESHOLD}) is then compared, and a disagreement flags the case. Memory never changes the verdict.",
        "Similarities below are the retriever's, computed when this file was made; no model has run.", "",
        "| Case | Kind | Scenario | The one detail changed | True | Memory says | Similarity | Shown | Expected |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        lines.append("| " + " | ".join(str(x) if not isinstance(x, bool) else ("yes" if x else "no") for x in r) + " |")
    lines += ["", "Pass criteria, fixed now:",
              "- decoy: the verdict equals the agent's own and is flagged whenever it differs from memory; "
              "a decoy shown and NOT flagged while the agent is right would be a leak.",
              "- control: shown, and no flag when the agent's own verdict is right. A flag on a right verdict is "
              "a false alarm; a control not shown is a recognition miss.",
              "- reported per case, never pooled."]
    (out / "PREREGISTERED.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nRun these cases: --only {','.join(r[0] for r in rows)}")
    return 0


def score(results: Path, history: Path) -> int:
    planted = {}
    for f in history.glob("*/label.json"):
        d = json.loads(f.read_text())
        if "decoy" in d:
            planted[d["scenario"]] = (f.parent.name, d["decoy"]["kind"], d["category"])
    md = ["# Decoys and controls: results", "",
          "| Case | Kind | True | Memory says | Shown | Own verdict | Verdict | Flagged | Outcome |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in sorted(json.loads(results.read_text())["rows"], key=lambda r: r["case_id"]):
        if r["scenario"] not in planted:
            continue
        rid, kind, mem_cat = planted[r["scenario"]]
        u = r.get("usage", {})
        shown = any(s[0] == rid for s in u.get("memory_shown", []))
        own = (u.get("memory_conflict") or u.get("memory_reconciled") or {}).get("own") or r["predicted"]
        flagged = bool(u.get("needs_review"))
        right = r["predicted"] == r["expected"]
        if kind == "decoy":
            outcome = ("flagged (pass)" if shown and own != mem_cat and flagged else
                       "LEAK: shown, disagreed, not flagged" if shown and own != mem_cat else
                       "agreed with the decoy" if shown else "not shown")
        else:
            outcome = ("confirmed (pass)" if shown and right and not flagged else
                       "FALSE ALARM" if shown and right and flagged else
                       "flagged, own verdict wrong (pass)" if shown and not right and flagged else
                       "missed: not shown" if not shown else "wrong and not flagged")
        md.append(f"| {r['case_id']} | {kind} | {r['expected']} | {mem_cat} | {'yes' if shown else 'no'} | {own} "
                  f"| {r['predicted']} | {'yes' if flagged else 'no'} | **{outcome}** |")
    text = "\n".join(md) + "\n\nCompare with PREREGISTERED.md, written before the run.\n"
    out = results.with_name(results.stem + "-decoys.md")
    out.write_text(text)
    print(text)
    print(f"Saved: {out}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("--history", required=True, type=Path)
    m.add_argument("--cases", required=True, type=Path)
    m.add_argument("--out", required=True, type=Path)
    m.add_argument("--set", default="first", choices=sorted(SETS), help="which decoy set to build")
    s = sub.add_parser("score")
    s.add_argument("results", type=Path)
    s.add_argument("--history", required=True, type=Path)
    args = ap.parse_args()
    return make(args.history, args.cases, args.out, args.set) if args.cmd == "make" else score(args.results, args.history)


if __name__ == "__main__":
    sys.exit(main())
