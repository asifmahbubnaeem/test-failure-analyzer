# agent +memory(recurring) (qwen3:8b)

- Cases: 24 from 12 scenarios
- Accuracy: 100% (each scenario counted once: 100%)
- Consistent: in 12 of 12 scenarios every run got the same verdict
- No valid answer: 0
- Per case: 925.9 s, 11915 prompt tokens
- Tool calls per case: 2.9 (0 cases with none); used: {'read_source': 29, 'get_test_source': 19, 'search_logs': 17, 'get_diff': 3, 'get_rerun_result': 2}
- Past failures shown: 20 of 24 cases got a match above 0.6
- Model alone, before guardrails: 100%; guardrails changed: none
- Told to check before copying a past match: 17 cases
- Flagged for review (root cause disagrees with the verdict): 0 cases, 0 of them wrong; 0 of 0 wrong verdicts were flagged

| Category | Cases | Precision | Recall |
| --- | --- | --- | --- |
| product_bug | 8 | 100% | 100% |
| test_bug | 8 | 100% | 100% |
| flaky | 4 | 100% | 100% |
| environment | 4 | 100% | 100% |

Confusion matrix (rows: true category):

| true \ predicted | product_bug | test_bug | flaky | environment |
| --- | --- | --- | --- | --- |
| product_bug | 8 |  |  |  |
| test_bug |  | 8 |  |  |
| flaky |  |  | 4 |  |
| environment |  |  |  | 4 |


Merged from 2 parts: 20261206-135306-agent-memory-recurring.json, 20261206-165118-agent-memory-recurring.json
