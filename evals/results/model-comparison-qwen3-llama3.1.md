# Model comparison: qwen3:8b vs llama3.1:8b

Same 24 lab cases, no memory, analyzer code 90832f6, temperature 0, on the author's laptop (ThinkPad E14
Gen 6, CPU). Run as alternating acts (evals/run_acts.py --plan models). Merged results:
qwen3 `20261219-202507-agent-merged`, llama3.1 `20261219-223028-agent-merged`.

| | qwen3:8b | llama3.1:8b |
| --- | --- | --- |
| Right | **18 of 24 (75%)** | 17 of 24 (71%) |
| Product bugs | 5 of 8 | **8 of 8** |
| Test bugs | **6 of 8** | 2 of 8 |
| Flaky | 4 of 4 | 4 of 4 |
| Environment | 3 of 4 | 3 of 4 |
| Said "product bug" | 7 times | 12 times |
| Model alone, before guardrails | 62.5% | 70.8% |
| Minutes per case | 16.3 | 20.8 |
| Tool calls per case | 3 to 6 | 5 on 20 of 24 cases |
| Wrong verdicts flagged by the root-cause check | 0 of 6 | 0 of 7 |

- Nearly tied overall, with opposite errors: qwen3 blames the test for app bugs; llama3.1 calls most
  test bugs product bugs.
- Complementary: at least one model is right on 23 of 24 cases. When they agree (13 cases) they are
  right 12 times; on the 11 cases where they disagree, one of them is always wrong.
- The one case both miss: case-0016 (test bug: a password typo in test data), both say environment.
- The root-cause check flagged none of the 13 wrong verdicts.

## Replay: a "wrong side" flag

Flag a test_bug verdict when the related change (tfa/relevance.py) is only in app code, and a
product_bug verdict when it is only in test code. Replayed on the recorded verdicts, no model run:

| | Wrong verdicts caught | False alarms on right verdicts |
| --- | --- | --- |
| qwen3:8b | 4 of 6 | 0 of 18 |
| llama3.1:8b | 3 of 7 | 0 of 17 |

Caveat: the relevance check was written on this lab, so these are in-sample numbers.

## Shipped: the wrong-side flag (tfa/guardrails.py side_conflict)

Counted on every recorded 24-case run. On this lab the flag's behaviour is fixed in advance: the
relevance check reads the side right wherever it reads one, so it fires on every product/test swap
except the password-typo cases and on no right verdict. These counts describe the lab; the real test
is CI runs the check was not written on.

| Run | Wrong verdicts | Caught by the side flag | Caught by the root-cause check | Side flags on right verdicts |
| --- | --- | --- | --- | --- |
| week 2 (qwen3, no memory) | 6 | 4 | 0 | 0 |
| new-failure memory (qwen3) | 4 | 4 | 0 | 0 |
| comparison: qwen3 | 6 | 4 | 0 | 0 |
| comparison: llama3.1 | 7 | 3 | 0 | 0 |
