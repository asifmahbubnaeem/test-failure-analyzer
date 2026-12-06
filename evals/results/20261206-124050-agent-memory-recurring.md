# agent +memory(recurring) (qwen3:8b)

- Cases: 4 from 4 scenarios
- Accuracy: 100% (each scenario counted once: 100%)
- No valid answer: 0
- Per case: 1017.2 s, 11390 prompt tokens
- Tool calls per case: 2.0 (0 cases with none); used: {'get_diff': 2, 'get_test_source': 2, 'read_source': 2, 'search_logs': 2}
- Past failures shown: 4 of 4 cases got a match above 0.6
- Model alone, before guardrails: 100%; guardrails changed: none
- Told to check before copying a past match: 4 cases
- Flagged for review (root cause disagrees with the verdict): 0 cases, 0 of them wrong; 0 of 0 wrong verdicts were flagged

| Category | Cases | Precision | Recall |
| --- | --- | --- | --- |
| product_bug | 2 | 100% | 100% |
| test_bug | 1 | 100% | 100% |
| environment | 1 | 100% | 100% |

Confusion matrix (rows: true category):

| true \ predicted | product_bug | test_bug | environment |
| --- | --- | --- | --- |
| product_bug | 2 |  |  |
| test_bug |  | 1 |  |
| environment |  |  | 1 |

