# Test Failure Analyzer

An AI agent that reads a failed CI run and says **why** it failed: a bug in the product, a bug in
the test, a flaky test, a broken environment, or a CI infrastructure problem. Every version is
scored against labelled failures before it ships.

**Status: v0.2.2.** It runs in CI as a GitHub Action, posts its verdict to the job summary and,
on pull requests, as a comment ([example](https://github.com/asifmahbubnaeem/tfa-failure-lab/pull/1)).
A hand-written agent loop in which qwen3:8b investigates with read-only tools (rerun results, the
run's diff, test and app source, log search, what the page showed when a test failed) and gives one
validated verdict. Code then checks it:

- **Rerun rule:** a failed test that passed on rerun is flaky, whatever the model concluded.
- **Wrong-side flag:** a test-bug verdict when the only change related to the failure is in app
  code (or the reverse) is flagged for review.
- **Memory with a cause gate:** a resolved past failure is matched only if the details that decide
  a cause agree (rerun outcome, server errors, side of the related change). Memory never changes a
  verdict; a disagreement flags it.

On the lab's labelled failures:

| | Right |
| --- | --- |
| One-prompt baseline (v2 cases) | 12 of 24 (50%) |
| Agent, week 2 (v2 cases) | 18 of 24 (75%) |
| **Agent now, same v2 cases** | **18 of 24 (75%)** |
| Agent now, v3 cases (the same scenarios, recollected; with or without page dumps) | 21 of 24 (88%) |
| Wrong verdicts the wrong-side flag caught (v3 cases, both runs) | 5 of 6, no right verdict flagged |
| Near-miss decoys memory showed, before and after the cause gate | 10 of 12, then 0 of 12 |

The agent's own accuracy has not moved since week 2: on the same cases it gets the same 18 right. What changed is what checks it. The v3 runs scored higher because they differ from the v2 runs, not because the analyzer improved. Every number comes from the lab it was developed on, so read it as a direction, not a guarantee.
24 cases from 12 scenarios is a small set. The agent's gain over the baseline (10 cases it gets
right that the baseline misses, 4 the other way) gives an exact McNemar p of about 0.18, and the
two runs of a scenario are not independent. Read the differences as directions, not proof; a
larger case set is planned.

## Use it in your CI

Add a job that runs after your tests fail. It installs [Ollama](https://ollama.com) on the
runner, runs qwen3:8b locally (no API key, nothing leaves the runner), and posts the verdict to the
job summary and, on pull requests, as a comment.

```yaml
  analyze:
    needs: test                        # your test job
    if: failure() && needs.test.result == 'failure'
    runs-on: ubuntu-latest
    timeout-minutes: 60
    permissions:
      contents: read
      pull-requests: write             # for the PR comment
    steps:
      - uses: actions/checkout@v4
      - uses: actions/download-artifact@v4   # the reports your test job uploaded
        with:
          name: test-reports
          path: run
      - uses: asifmahbubnaeem/test-failure-analyzer@v0.2.2
        with:
          junit: run/junit.xml
          rerun: run/rerun.xml         # failed tests rerun once: strongly recommended
          test-log: run/test_log.txt
          app-log: run/app.log
          source: .
```

| Input | Required | What it is |
| --- | --- | --- |
| `junit` | yes | JUnit XML of the run |
| `rerun` | no | JUnit XML of rerunning only the failed tests once (`pytest --lf`); how flaky tests are told apart |
| `test-log` | no | The test runner's output |
| `app-log` | no | The application's log during the tests |
| `diff` | no | What changed in this run, as a diff |
| `source` | no | Folder with the tested code |
| `test-paths` | no | Folders or files that are test code, space-separated, e.g. `tests/ pages/ utils/`. Set it if your test helpers live in folders with ordinary names, or the repository holds only tests |
| `page-dumps` | no | Folder with one text file per failed test: what its page showed (see the lab's `suite/tests/conftest.py`) |
| `history` | no | Folder of resolved past failures, so repeats are recognised |
| `model` | no | Ollama model, default `qwen3:8b` |
| `comment` | no | Comment on the PR, default `true` |

Outputs: `category`, `needs-review` (true when a check disagrees with the verdict: the related
change is on the other side, the root cause reads like another category, or a similar past
failure was resolved differently; the report says which) and `verdict-json`. The step never fails your pipeline: if it can't analyze, it says so in the summary.

On the lab's demo PR, a tax-rounding bug, the whole job took 7.5 minutes on a standard GitHub
runner: 36 s to install Ollama, seconds to download the 5.2 GB model (cached after the first run),
and 6 minutes to investigate. It named the bug and quoted the faulty line from the PR's diff. It is
AI triage: a starting point for a person, not a decision. A new failure it hasn't seen is right
roughly 75 to 85% of the time on the lab's cases.

## How it is measured

The failures come from [tfa-failure-lab](https://github.com/asifmahbubnaeem/tfa-failure-lab), a
small shop with an end-to-end suite and switches that break it on purpose. Because each failure is
caused on purpose, its label is known for certain. The current set has 24 failed CI runs from 12
scenarios, two runs each; the two differ only in an unrelated change (CSS, footer, a helper, compose
file), so each scenario is seen with different surrounding noise:

| Category | Cases | Example |
| --- | --- | --- |
| product_bug | 8 | Tax truncated but total rounded, so item + tax ≠ total |
| test_bug | 8 | A locator that no longer exists; a typo in test data |
| flaky | 4 | The cart API returns HTTP 500 on some calls |
| environment | 4 | Database unreachable; a missing config value |

The analyzer sees only what a CI run produces (JUnit report, test log, application log, a rerun of
the failed tests, the run's diff and a snapshot of the source), never the label. A leak check
rejects any case whose files hint at the answer. Several cases are deliberately hard: four different root causes all surface as a
Playwright timeout.

Two scores are reported: plain accuracy, and accuracy with each scenario counted once (so
repeated identical failures don't inflate the number).

## Results, week 2: the agent

All on a CPU-only laptop, qwen3:8b through Ollama, temperature 0.

| Version | Accuracy | Each scenario once | Time per case | Prompt tokens per case |
| --- | --- | --- | --- | --- |
| Majority guess (always `product_bug`) | 33% | 33% | – | – |
| One-prompt baseline | 50% | 50% | 127 s | ~900 |
| Agent, model's own answer | 62% | – | 924 s | ~14,000 |
| **Agent + rerun guardrail** | **75%** | **75%** | 924 s | ~14,000 |

| Category | Baseline recall | Agent + guardrail recall |
| --- | --- | --- |
| product_bug | 50% | 62% |
| test_bug | 25% | 75% |
| flaky | 50% | 100% |
| environment | 100% | 75% |

What the numbers say:

- **Investigating helps most where the answer is in the code.** Reading the diff and the failing
  test fixed seven baseline misses: a cart query changed to match on name, a renamed locator, a
  reversed sort assertion, a password typo in test data. It also got four runs wrong that the
  baseline got right, so the gain is real but not free.
- **The guardrail does what the model won't.** In three flaky runs the model saw that the failed
  tests passed on rerun, said so in its own evidence, and still chose another category. The rule
  "a failed test passed on rerun with no change → flaky" (how CI tools define a flaky test) fixed
  all three and changed no other case.
- **Product bug vs test bug is the remaining weakness.** Four of six misses are on that line, most
  of them timeouts: when the app fails to show a validation error, the model blames the test's
  waiting logic.
- **Near-identical failures can get different verdicts.** In three scenarios the two runs, which
  differ only in an unrelated change, got different verdicts. Week 6 showed this is not sampling:
  the same case gives the same verdict every time at temperature 0, so the unrelated change is
  what moves the answer.
- **It costs about 7× the time and 15× the tokens of the baseline.**

The early agent versions scored 0 of 4 and then 2 of 4 on a four-case smoke set; their runs and
traces are kept in `evals/results/` to show what each fix changed.

## Results, week 3: memory of past failures

The agent now gets a memory: resolved failures, each stored as a **signature** (failing tests,
normalised error messages, awaited locators, rerun outcome, server-error pattern, app exceptions,
changed files, all built by code) and a **resolution** (category and root cause). When a new
failure arrives, the closest past failures above a similarity of 0.6 are put in the agent's first
message, with what they have in common. A `search_history` tool lets it look further.

**Keeping it honest.** History is a separate set of 12 lab runs, one per scenario, never scored;
no eval case is ever added to it. Two modes are scored:

- **recurring:** every eval case has a matching past failure, as when a failure comes back;
- **new failure:** the case's own scenario is hidden, so only unrelated past failures can match.

**Retrieval first, without the model** (`evals/retrieval_eval.py`, seconds to run):

| Retriever | True match first | In top 3 | True matches shown with no wrong one |
| --- | --- | --- | --- |
| **Keyword, per-part similarity** | **96%** | **100%** | **21 of 24** |
| Embeddings (nomic-embed-text) | 83% | 92% | 18 of 24 |
| Hybrid (mean of both) | 96% | 100% | 20 of 24 |

Embeddings lost: every signature has the same layout, so to an embedding model all failures look
alike (every score between 0.83 and 0.97). Exact parts such as test names, locators and server
error patterns separate failures better than "similar meaning". Comparing each part of the
signature on its own mattered too: scored as one bag of features, a password typo and a database
outage, each breaking about 15 tests, looked 77% alike; part by part, the worst wrong match fell to 50%.

**The agent, all 24 cases in each mode:**

| | Week 2 agent | Memory, new failure | Memory, recurring |
| --- | --- | --- | --- |
| Accuracy | 75% | 83% | **100%** |
| Model alone, before the guardrail | 62% | 83% | 100% |
| Both runs of a scenario agree | 9 of 12 | 10 of 12 | **12 of 12** |
| Time per case | 924 s | 967 s | 668 s |
| Prompt tokens per case | ~14,000 | ~15,000 | ~6,300 |
| Cases shown a past match | – | 0 of 24 | 20 of 24 |

What the numbers say:

- **For a failure seen before, memory is a clear win:** every case right, both runs of every
  scenario agree, at less than half the tokens.
- **But the model copies instead of checking.** Of the 20 cases shown a match, 17 answered with no
  tool call at all, despite the instruction that a past resolution is evidence to check, not an
  answer to copy. A wrong past resolution would be copied just as confidently. Making it verify
  before it copies is a week 4 guardrail.
- **With nothing on record, it still investigates.** The flaky runs vary too much to match their
  past run (they stay under the cut-off); the agent investigated each and labelled all four itself.
- **One run is not a measurement.** In new-failure mode no match was ever shown, so the agent ran
  almost exactly as in week 2: one extra tool it never called, one extra sentence in the final
  prompt. Its own accuracy still moved from 62% to 83%. For a failure it has not seen, the honest
  claim is roughly 75 to 85%; telling small changes apart needs several runs per version.
- **Product bug vs test bug is still the weak spot.** Three of the four new-failure misses are
  product bugs called test bugs, and in one the model's own root cause names the product bug.
  A check that the category agrees with the stated root cause is the other week 4 guardrail.

Full reports, including every answer and a step-by-step trace of each agent run, are in
`evals/results/`. The week 3 runs were split into parts of 8 to 12 cases and merged with
`evals/merge_results.py`; the merged reports end in `-merged.md`.

## Results, week 4: guardrails that check the model

Two weeks of traces showed the same pattern: the model has the evidence and still does the wrong
thing. Week 4 adds code that checks it, rather than prompts that ask it nicely.

**1. Verify before copying.** In week 3, 17 of the 20 cases shown a past match answered with no
tool call at all. Now, if the agent was shown a match and tries to finish without looking at
anything, code refuses once: check this run first. Run on all 24 cases in recurring mode:

| Recurring mode, 24 cases | Week 3 | Week 4 |
| --- | --- | --- |
| Correct | 100% | 100% |
| Both runs of a scenario agree | 12 of 12 | 12 of 12 |
| Shown a match and answered without checking anything | 17 of 20 | **0 of 20** |
| Tool calls per case | 1.5 | 2.9 |
| Time per case | 668 s | 926 s |
| Prompt tokens per case | ~6,300 | ~11,900 |

17 cases were refused once and then checked; the other 3 checked on their own. The checks were
real: each read this run's diff, test or app code, or logs, for the specific cause the past
resolution named. Checking never talked the agent out of a correct match. It costs about twice the
tokens of copying, still well under a full investigation (~15,000).

**2. Root cause vs category, as a flag.** The model sometimes writes the right diagnosis and
labels it wrong: "the app checks for None instead of empty strings, so no error shows", labelled
test_bug. A second short call asks which category the root cause sentence alone describes.
Before running the agent again, this was replayed on all 72 verdicts already recorded
(`evals/replay_root_check.py`, 12 minutes). Used as an override, it fixed 1 verdict and broke 2:
the same model misreads the sentence as often as it mislabels the verdict. So a disagreement
between product_bug and test_bug now **flags the case for review** and leaves the verdict alone.
It flagged 3 of the 72 old verdicts, one of them wrong; in the week 4 run every verdict was right
and nothing was flagged.

New-failure mode was not rerun: no match is shown there, so verify-before-copy never acts, and the
flag does not change verdicts.

## Results, week 6: what if a memory is wrong?

Readers of the week 4 write-up pointed out that a check which can't disagree is just a receipt: in
week 4 every memory was correct, so every check agreed. So I planted wrong, plausible resolutions
for four scenarios in a copy of the history (`evals/canary.py`), one of each kind of mistake a team
might file, and ran their 8 cases with the past match shown to the agent:

| Memory timing | Right | Copied the planted lie | Flagged for review |
| --- | --- | --- | --- |
| Shown first, checked before answering (week 4) | 2 of 8 | 6 | 1 |
| Agent decides first, then may reconcile with memory | 2 of 8 | 6 (switched 5 correct answers to the lie) | 7 |
| **Agent decides first, its verdict stands, memory only flags** | **7 of 8** | 1 | 7 |

The traces show motivated reasoning, not missing evidence. Shown "resolved as a test bug", the
agent read the `ROUND_DOWN` line that caused the bug and still argued for a test bug. Shown
"resolved as a product bug", it read the diff where the test's assertion had been edited and
explained it away. Investigating first worked: its own verdict was right in 7 of 8. Weighing memory
afterwards undid it.

So memory no longer changes an answer. The agent investigates without it; then the closest past
failure is compared, and a disagreement flags the case ("this investigation found X; a similar past
failure was resolved as Y; check which"). On the normal, correct history this keeps the agent's
own accuracy (20 of 24, from new-failure mode) and flags exactly its 4 wrong verdicts and nothing
else. Both numbers for the default come from recorded runs, not a new one. Copying gave 100% on
correct history; that 100% was memory doing the work, and it broke as soon as a memory was wrong.

```sh
python3 evals/canary.py make --history ../tfa-failure-lab/history --out evals/canary-history
python3 evals/run_eval.py --cases ../tfa-failure-lab/cases --predictor agent \
  --history evals/canary-history --memory recurring --only <the cases it prints>
python3 evals/canary.py score evals/results/<that run>.json --history evals/canary-history
# --memory-timing first, or --memory-reconcile: the earlier behaviours, for comparison
```

### Near misses: a match is not a repeat

Memory only flags, but a flag from the wrong past failure is still noise. So I built near-miss
decoys (a past failure that looks the same but differs in one detail that changes the cause) and
true-repeat controls (looks different, same cause), with every expected outcome committed before
anything ran (`evals/decoys.py`, `PREREGISTERED.md` in each set). Printed as one sorted list, the
similarity scores interleave: decoys at 0.88, true repeats that look different at 0.75 and 0.58
(`evals/decoy-history/SCORES.md`). No cut-off separates cause from surface.

The fix is a gate, not a better score (`tfa/gate.py`): a past failure that differs in a detail
that decides the cause is not a repeat, whatever it scores. A detail earned its place only if it
differed far more often across causes than within one, on ordinary history
(`evals/gate-field-rates.md`). Which files changed did not: every run also carries unrelated
changes. Which *related* files changed did, once a check could tell them apart
(`tfa/relevance.py`: the failing test's own file, or changed lines sharing a word with the
failure; on ordinary history it kept 21 of 24 cause files and 0 of 36 unrelated changes).

| Gate | Decoys shown | Controls shown | True repeats shown, ordinary history |
| --- | --- | --- | --- |
| None (score only) | 10 of 12 | 8 of 12 | 20 of 24 |
| Rerun + server errors + side of the related change | **0 of 12** | 8 of 12 | 20 of 24 |

Rules were frozen and their per-case outcomes predicted on a fresh set before scoring it: 12 of
12 held (`evals/decoy-history-fresh/GATE-RESULT-E.md`). Known cost: a flaky failure whose rerun
happened to fail again is no longer matched by one that passed. Caveat: the relevance check was
written after reading the lab's patches; the fresh set is its only out-of-sample test, and it is
small. Every past failure the gate sets aside is recorded (`memory_gated`) and named in the report,
so a wrong removal can be seen. `--memory-gate off` restores the score-only behaviour.

## Results, week 6: two models, and a flag for blaming the wrong side

The same 24 cases, no memory, on qwen3:8b and llama3.1:8b
(`evals/results/model-comparison-qwen3-llama3.1.md`): 18 vs 17 right, with opposite mistakes.
qwen3 blames the test for app bugs; llama3.1 calls most test bugs product bugs (2 of 8 test bugs
right). At least one of them is right on 23 of 24 cases. The root-cause review check flagged none of
the 13 wrong verdicts.

Both models' common mistake is finding the changed line and blaming the wrong side. So the analyzer
now flags a test-bug verdict when the only change related to the failure is in app code, and the
reverse (`side_conflict` in `tfa/guardrails.py`, using `tfa/relevance.py`). The verdict stands; the
report says which files point the other way. On the recorded runs it catches 3 to 4 wrong verdicts
per run and flags no right one, but on this lab that is fixed in advance by the relevance check,
which was written here. Real CI runs are its test.

### Page dumps, and a determinism check

Suggested by a reader (Remy Calder). **Determinism:** qwen3 gave the same verdict on all 24 cases in
two runs three weeks apart (`evals/results/determinism-qwen3-week2-vs-week6.md`). **Page dumps:**
the lab's suite now writes what each failed test's page showed (URL, visible text, form fields,
passwords masked), and the agent reads it. On 24 recollected cases (`tfa-failure-lab/cases-v3`),
each run with and without the dumps: 21 of 24 both ways. The dumps fixed two verdicts and broke
two; in one, the model saw the item still in the cart and never opened the code change. All six
mistakes were product bug vs test bug, and the wrong-side flag caught five
(`evals/results/page-dumps-comparison.md`). The v3 cases replay the same code changes as the v2
cases the flag was written on, so that is not an out-of-sample test.

## Limits

- **Measured mostly on one lab.** On another project, a Playwright + TypeScript suite, it got 1 of 4
  real breaks right; the wrong-side flag caught 1 of the 3 misses, and two misses exposed analyzer
  bugs, fixed since (`evals/results/real-world-conduit.md`).
- **Test frameworks:** test code is read for pytest and Playwright Test (TypeScript/JavaScript); other
  frameworks get the logs, diff and source files, but not the failing test's own block.
- **Slow on a CPU:** about 7.5 minutes per failed run on a standard GitHub runner, 16 on a laptop.
- **A small local model:** right on roughly 75 to 88% of the lab's cases; product bug vs test bug
  is where it goes wrong, which is what the wrong-side flag is for.
- **The wrong-side flag needs words in common** between a change and its failure: a typo in test
  data, for example, gives it nothing to go on.

## Run it

Python 3.11+, standard library only. The baseline and the agent need [Ollama](https://ollama.com)
with `qwen3:8b`.

```sh
# analyze one failed run on your machine
python3 -m tfa analyze --junit reports/junit.xml --rerun reports/rerun.xml \
  --test-log test_log.txt --app-log app.log --source . --markdown verdict.md

# the evals
git clone https://github.com/asifmahbubnaeem/tfa-failure-lab ../tfa-failure-lab

python3 evals/run_eval.py --cases ../tfa-failure-lab/cases --predictor majority
python3 evals/run_eval.py --cases ../tfa-failure-lab/cases --predictor baseline --model qwen3:8b
python3 evals/run_eval.py --cases ../tfa-failure-lab/cases --predictor agent --model qwen3:8b
# --no-guardrails: the model's answers only; --only case-0001,case-0002: a subset

# with memory: --memory recurring, or new (the case's own scenario hidden)
python3 evals/run_eval.py --cases ../tfa-failure-lab/cases --predictor agent \
  --history ../tfa-failure-lab/history --memory recurring

# retrieval alone, no model needed for keyword (embedding/hybrid need nomic-embed-text in Ollama)
python3 evals/retrieval_eval.py --cases ../tfa-failure-lab/cases --history ../tfa-failure-lab/history \
  --retrievers keyword,embedding,hybrid

# a run split into parts (--only): merge them into one report
python3 evals/merge_results.py evals/results/<part1>.json evals/results/<part2>.json

# a whole eval as unattended acts: each part committed and pushed, resumable, then merged
nohup python3 evals/run_acts.py --plan week4-recurring > evals/acts.log 2>&1 &

# replay the root-cause check on recorded verdicts (one short call per case)
python3 evals/replay_root_check.py evals/results/<results>.json

python3 -m unittest discover -s tests -t .
```

## Layout

| Path | What |
| --- | --- |
| `tfa/parsers/` | JUnit reader; log summaries (exception lines, HTTP status counts) |
| `tfa/case.py` | Loads a case's files, never its label |
| `tfa/schema.py` | Failure categories and the verdict the model must return |
| `tfa/baseline.py` | One prompt, no tools |
| `tfa/tools.py` | The agent's read-only tools, each with a size cap |
| `tfa/agent.py` | The agent loop: step limit, tool budget, validated final verdict |
| `tfa/guardrails.py` | Deterministic rules applied after the model answers; each records when it fired |
| `tfa/signature.py` | A failure's signature, built by code, with run-to-run noise normalised away |
| `tfa/history.py` | Resolved past failures: signature + resolution |
| `tfa/retrieve.py` | Keyword (per-part similarity), embedding and hybrid retrievers |
| `tfa/relevance.py` | Which changed files are related to the failure, and which are other changes in the run |
| `tfa/gate.py` | Must-match details: a past failure that differs in one is not a repeat |
| `tfa/memory.py` | Past matches that pass the gate, above the cut-off; what the gate set aside; what each shares with this run |
| `evals/run_eval.py` | Runs a predictor over labelled cases: accuracy, consistency, per-category scores, confusion matrix |
| `evals/retrieval_eval.py` | Scores retrievers without the model |
| `evals/merge_results.py` | Merges a run split into parts |
| `evals/run_acts.py` | Runs a whole eval as resumable acts, committing each part |
| `evals/replay_root_check.py` | Replays the root-cause check on recorded verdicts |
| `evals/canary.py` | Plants wrong resolutions in a copy of the history, and scores caught vs copied |
| `evals/decoys.py` | Near-miss decoys and true-repeat controls, pre-registered; `--set fresh` for the second set |
| `evals/gate.py`, `evals/relevance.py` | Gate survival and per-field difference rates, against the lab's ground truth |
| `action.yml`, `tfa/cli.py` | The GitHub Action, and the `python -m tfa analyze` command it runs |
