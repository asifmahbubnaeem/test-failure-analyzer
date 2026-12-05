# agent +memory(recurring) (qwen3:8b)

- Cases: 12 from 6 scenarios
- Accuracy: 100% (each scenario counted once: 100%)
- Consistent: in 6 of 6 scenarios every run got the same verdict
- No valid answer: 0
- Per case: 549.1 s, 3294 prompt tokens
- Tool calls per case: 0.0 (12 cases with none); used: {}
- Past failures shown: 12 of 12 cases got a match above 0.6
- Model alone, before guardrails: 100%; guardrails changed: none

| Category | Cases | Precision | Recall |
| --- | --- | --- | --- |
| product_bug | 8 | 100% | 100% |
| test_bug | 4 | 100% | 100% |

Confusion matrix (rows: true category):

| true \ predicted | product_bug | test_bug |
| --- | --- | --- |
| product_bug | 8 |  |
| test_bug |  | 4 |

