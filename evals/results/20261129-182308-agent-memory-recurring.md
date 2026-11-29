# agent +memory(recurring) (qwen3:8b)

- Cases: 4 from 4 scenarios
- Accuracy: 100% (each scenario counted once: 100%)
- No valid answer: 0
- Per case: 532.3 s, 3697 prompt tokens
- Tool calls per case: 0.2; used: {'search_logs': 1}
- Past failures shown: 4 of 4 cases got a match above 0.6
- Model alone, before guardrails: 100%; guardrails changed: none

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

