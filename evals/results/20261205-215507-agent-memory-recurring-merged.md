# agent +memory(recurring) (qwen3:8b)

- Cases: 24 from 12 scenarios
- Accuracy: 100% (each scenario counted once: 100%)
- Consistent: in 12 of 12 scenarios every run got the same verdict
- No valid answer: 0
- Per case: 667.5 s, 6320 prompt tokens
- Tool calls per case: 1.5 (17 cases with none); used: {'search_logs': 14, 'read_source': 12, 'get_test_source': 7, 'get_rerun_result': 2}
- Past failures shown: 20 of 24 cases got a match above 0.6
- Model alone, before guardrails: 100%; guardrails changed: none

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


Merged from 2 parts: 20261205-215507-agent-memory-recurring.json, 20261205-234832-agent-memory-recurring.json
