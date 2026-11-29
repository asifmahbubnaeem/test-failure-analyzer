# Test Failure Analyzer

An AI agent that reads a failed CI run and says **why** it failed: a bug in the product, a bug in
the test, a flaky test, a broken environment, or a CI infrastructure problem. Every version is
scored against labelled failures before it ships.

**Status: week 2 of 6.** A hand-written agent loop in which qwen3:8b investigates with read-only
tools (rerun results, the run's diff, test and app source, log search), then gives one validated
verdict, which a deterministic guardrail checks. On 24 labelled failures it scores **75%**, against
50% for a one-prompt baseline on the same model.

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

## Results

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
- **An 8B model is not stable on near-identical failures.** In three scenarios the two runs, which
  differ only in an unrelated change, got different verdicts.
- **It costs about 7× the time and 15× the tokens of the baseline.**

The early agent versions scored 0 of 4 and then 2 of 4 on a four-case smoke set; their runs and
traces are kept in `evals/results/` to show what each fix changed.

Full reports, including every answer and a step-by-step trace of each agent run, are in
`evals/results/`.

## Run it

Python 3.11+, standard library only. The baseline needs [Ollama](https://ollama.com) with
`qwen3:8b`.

```sh
git clone https://github.com/asifmahbubnaeem/tfa-failure-lab ../tfa-failure-lab

python3 evals/run_eval.py --cases ../tfa-failure-lab/cases --predictor majority
python3 evals/run_eval.py --cases ../tfa-failure-lab/cases --predictor baseline --model qwen3:8b
python3 evals/run_eval.py --cases ../tfa-failure-lab/cases --predictor agent --model qwen3:8b
# --no-guardrails: the model's answers only; --only case-0001,case-0002: a subset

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
| `evals/` | Runs a predictor over labelled cases and writes accuracy, per-category scores and a confusion matrix |
