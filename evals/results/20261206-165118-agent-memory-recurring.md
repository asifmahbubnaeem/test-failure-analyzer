# agent +memory(recurring) (qwen3:8b)

- Cases: 12 from 6 scenarios
- Accuracy: 100% (each scenario counted once: 100%)
- Consistent: in 6 of 6 scenarios every run got the same verdict
- No valid answer: 0
- Per case: 961.5 s, 13269 prompt tokens
- Tool calls per case: 3.8 (0 cases with none); used: {'search_logs': 17, 'read_source': 15, 'get_test_source': 10, 'get_diff': 2, 'get_rerun_result': 2}
- Past failures shown: 8 of 12 cases got a match above 0.6
- Model alone, before guardrails: 100%; guardrails changed: none
- Told to check before copying a past match: 5 cases
- Flagged for review (root cause disagrees with the verdict): 0 cases, 0 of them wrong; 0 of 0 wrong verdicts were flagged

| Category | Cases | Precision | Recall |
| --- | --- | --- | --- |
| test_bug | 4 | 100% | 100% |
| flaky | 4 | 100% | 100% |
| environment | 4 | 100% | 100% |

Confusion matrix (rows: true category):

| true \ predicted | test_bug | flaky | environment |
| --- | --- | --- | --- |
| test_bug | 4 |  |  |
| flaky |  | 4 |  |
| environment |  |  | 4 |

