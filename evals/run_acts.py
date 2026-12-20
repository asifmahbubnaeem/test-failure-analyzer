#!/usr/bin/env python3
"""Run a full eval as a series of acts, unattended, and keep every finished part safe.

    nohup python3 evals/run_acts.py --plan week4 > evals/acts.log 2>&1 &
    python3 evals/run_acts.py --plan models --max-acts 2     # one session (~3 h), then stop

Each act is one run_eval.py --only part. After each act its results are committed and pushed, so
a laptop that dies halfway loses at most the act in progress. Restarting the same command skips
the acts already done. When all parts of a mode are done, they are merged into one report
(merge_results.py) and that is committed too.

The code version is recorded when a plan starts; if the analyzer code changes before the plan is
finished, the script stops rather than mix parts from different versions.

Progress goes to the log (one line per event, with times) and to evals/acts-<plan>.json.
"""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES = "../tfa-failure-lab/cases"
HISTORY = "../tfa-failure-lab/history"


def ids(a: int, b: int) -> str:
    return ",".join(f"case-{n:04d}" for n in range(a, b + 1))


PLANS = {
    "week4": [
        ("new-1", "new", ids(1, 8)),
        ("new-2", "new", ids(9, 16)),
        ("new-3", "new", ids(17, 24)),
        ("recurring-1", "recurring", ids(1, 12)),
        ("recurring-2", "recurring", ids(13, 24)),
    ],
    # Week 4's changes only act when a past match is shown, i.e. in recurring mode.
    "week4-recurring": [
        ("recurring-1", "recurring", ids(1, 12)),
        ("recurring-2", "recurring", ids(13, 24)),
    ],
    # Week 6: the same 24 cases, no memory, today's code, one model against another. Acts alternate
    # between the models, so a run stopped halfway still compares like with like.
    "models": [
        (f"{tag}-{i}", "none", ids(a, b), model)
        for i, (a, b) in enumerate([(1, 8), (9, 16), (17, 24)], 1)
        for tag, model in (("qwen3", "qwen3:8b"), ("llama3.1", "llama3.1:8b"))
    ],
    # Determinism (suggested by Remy Calder): qwen3 on the same 24 cases again, at temperature 0,
    # to compare verdict by verdict with the comparison run. Each part mixes the categories, so a
    # partial run is not a sample of one category.
    "repeat-qwen3": [
        (f"repeat-{i}", "none", ",".join(f"case-{n:04d}" for n in part), "qwen3:8b")
        for i, part in enumerate([(1, 2, 3, 9, 10, 11, 17, 21), (4, 5, 6, 12, 13, 14, 18, 22),
                                  (7, 8, 15, 16, 19, 20, 23, 24)], 1)
    ],
    # Page dumps (suggested by Remy Calder): qwen3 on the v3 cases, which carry a dump of what each
    # failed test's page showed, with and without the dumps. Same cases both ways; parts alternate
    # and mix the categories.
    "page-dumps": [
        (f"{tag}-{i}", "none", ",".join(f"case-{n:04d}" for n in part), "qwen3:8b",
         ["--cases", "../tfa-failure-lab/cases-v3", *flags])
        for i, part in enumerate([(1, 2, 3, 9, 10, 11, 17, 21), (4, 5, 6, 12, 13, 14, 18, 22),
                                  (7, 8, 15, 16, 19, 20, 23, 24)], 1)
        for tag, flags in (("dumps", []), ("no-dumps", ["--no-page-dumps"]))
    ],
}


def log(msg: str) -> None:
    print(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {msg}", flush=True)


def git(*args: str) -> tuple[int, str]:
    p = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    return p.returncode, (p.stdout + p.stderr).strip()


def code_version() -> str:
    """Commit of the analyzer code, plus a marker if tfa/ has uncommitted changes."""
    # The last commit that touched the code, not HEAD: committing results moves HEAD.
    _, head = git("log", "-1", "--format=%h", "--", "tfa", "evals/run_eval.py")
    _, dirty = git("status", "--porcelain", "--", "tfa", "evals/run_eval.py")
    return head + ("-dirty" if dirty else "")


def save_and_push(message: str, state_file: Path) -> None:
    git("add", "evals/results", str(state_file.relative_to(ROOT)))
    code, out = git("commit", "-m", message + "\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>")
    if code != 0 and "nothing to commit" not in out and "nothing added to commit" not in out:
        log(f"commit failed: {out.splitlines()[-1] if out else code}")
        return
    code, out = git("push")
    log("pushed" if code == 0 else f"push failed, will be pushed with a later commit: {out.splitlines()[-1] if out else code}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", choices=sorted(PLANS), required=True)
    ap.add_argument("--dry-run", action="store_true", help="show what would run")
    ap.add_argument("--max-acts", type=int, help="stop after this many acts (a session); rerun to continue")
    args = ap.parse_args()

    state_file = ROOT / "evals" / f"acts-{args.plan}.json"
    state = json.loads(state_file.read_text()) if state_file.exists() else {}
    version = code_version()
    if "dirty" in version:
        log(f"stopping: the analyzer code has uncommitted changes ({version}); commit them first")
        return 1
    if state.get("code_version", version) != version:
        log(f"stopping: plan started on code {state['code_version']}, the code is now {version}. "
            f"Parts from different versions can't be merged; delete {state_file.name} to start over.")
        return 1
    state.setdefault("code_version", version)
    state.setdefault("parts", {})

    acts = PLANS[args.plan]
    todo = [a for a in acts if a[0] not in state["parts"]]
    log(f"plan {args.plan} on code {version}: {len(acts) - len(todo)} of {len(acts)} acts done, "
        f"{len(todo)} to run: {', '.join(a[0] for a in todo) or 'none'}")
    if args.dry_run:
        return 0
    if args.max_acts:
        todo = todo[:args.max_acts]
        log(f"this session: {', '.join(a[0] for a in todo)}")

    for name, mode, only, *more in todo:
        model = more[0] if more else None
        extra = list(more[1]) if len(more) > 1 else []
        log(f"act {name} started ({mode} mode, {only.count(',') + 1} cases" + (f", {model})" if model else ")"))
        t0 = time.time()
        cases = next((extra[i + 1] for i, a in enumerate(extra) if a == "--cases"), CASES)
        extra = [a for i, a in enumerate(extra) if a != "--cases" and (i == 0 or extra[i - 1] != "--cases")]
        cmd = [sys.executable, "-u", "evals/run_eval.py", "--cases", cases, "--predictor", "agent", "--only", only, *extra]
        if mode != "none":
            cmd += ["--history", HISTORY, "--memory", mode]
        if model:
            cmd += ["--model", model]
        p = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        lines = []
        for line in p.stdout:  # pass each case's line through as it finishes
            line = line.rstrip("\n")
            lines.append(line)
            if line.startswith("["):
                log(f"  {name} {line}")
        p.wait()
        saved = [line for line in lines if line.startswith("Saved: ")]
        if p.returncode != 0 or not saved:
            log(f"act {name} failed after {time.time() - t0:.0f} s; stopping. Last output:\n"
                + "\n".join(lines[-15:]))
            return 1
        part = saved[-1].removeprefix("Saved: ").split(" and ")[0]
        state["parts"][name] = str(Path(part).relative_to(ROOT)) if Path(part).is_absolute() else part
        state_file.write_text(json.dumps(state, indent=2) + "\n")
        acc = next((line for line in lines if line.startswith("- Accuracy:")), "")
        log(f"act {name} done in {(time.time() - t0) / 60:.0f} min {acc}")
        save_and_push(f"Eval {args.plan} part {name} ({mode} mode)", state_file)

        group = name.rsplit("-", 1)[0] if mode == "none" else mode  # the parts merged together
        mode_acts = [a[0] for a in acts if (a[0].rsplit("-", 1)[0] if a[1] == "none" else a[1]) == group]
        mode = group
        if all(a in state["parts"] for a in mode_acts) and f"merged-{mode}" not in state:
            parts = [state["parts"][a] for a in mode_acts]
            m = subprocess.run([sys.executable, "evals/merge_results.py", *parts], cwd=ROOT,
                               capture_output=True, text=True)
            if m.returncode == 0:
                state[f"merged-{mode}"] = parts[0].replace(".json", "-merged.json")
                state_file.write_text(json.dumps(state, indent=2) + "\n")
                acc = next((line for line in m.stdout.splitlines() if line.startswith("- Accuracy:")), "")
                log(f"{mode} mode complete, all parts merged {acc}")
                save_and_push(f"Eval {args.plan}: {mode} mode merged", state_file)
            else:
                log(f"merge of {mode} mode failed: {(m.stdout + m.stderr).strip().splitlines()[-1:]}")

    left = len([a for a in acts if a[0] not in state["parts"]])
    save_and_push(f"Eval {args.plan}: " + (f"session done, {left} acts left" if left else "finished"), state_file)
    log(f"plan {args.plan} " + (f"session done; {left} acts left, rerun the same command to continue" if left else "finished"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
