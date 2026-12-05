# agent +memory(recurring) (qwen3:8b)

- Cases: 12 from 6 scenarios
- Accuracy: 100% (each scenario counted once: 100%)
- Consistent: in 6 of 6 scenarios every run got the same verdict
- No valid answer: 0
- Per case: 785.8 s, 9346 prompt tokens
- Tool calls per case: 2.9 (5 cases with none); used: {'search_logs': 14, 'read_source': 12, 'get_test_source': 7, 'get_rerun_result': 2}
- Past failures shown: 8 of 12 cases got a match above 0.6
- Model alone, before guardrails: 100%; guardrails changed: none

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

