24 cases in both runs. Right: 18 vs 18. Verdict changed: 0.

| Case | Expected | Run A | Run B |
| --- | --- | --- | --- |

Review flag changed on 1 cases: case-0013

Run A: Week 2 (2026-11-29, qwen3:8b, no memory). Run B: the model comparison (2026-12-19/20,
qwen3:8b, no memory, code 90832f6). Temperature 0 both times; analyzer code changed in between.
No verdict changed on any of the 24 cases. So the twin cases that disagree (4 scenarios: pb-sort-price, tb-confirmation-text,
tb-password-typo, env-tax-rate-missing) differ because the cases differ, chiefly in each run's injected unrelated change, not because of
sampling. Suggested by Remy Calder. A planned third run (evals/run_acts.py --plan repeat-qwen3) was
not needed.
