# agent +memory(recurring) (qwen3:8b)

- Cases: 12 from 6 scenarios
- Accuracy: 100% (each scenario counted once: 100%)
- Consistent: in 6 of 6 scenarios every run got the same verdict
- No valid answer: 0
- Per case: 890.3 s, 10561 prompt tokens
- Tool calls per case: 2.0 (0 cases with none); used: {'read_source': 14, 'get_test_source': 9, 'get_diff': 1}
- Past failures shown: 12 of 12 cases got a match above 0.6
- Model alone, before guardrails: 100%; guardrails changed: none
- Told to check before copying a past match: 12 cases
- Flagged for review (root cause disagrees with the verdict): 0 cases, 0 of them wrong; 0 of 0 wrong verdicts were flagged

| Category | Cases | Precision | Recall |
| --- | --- | --- | --- |
| product_bug | 8 | 100% | 100% |
| test_bug | 4 | 100% | 100% |

Confusion matrix (rows: true category):

| true \ predicted | product_bug | test_bug |
| --- | --- | --- |
| product_bug | 8 |  |
| test_bug |  | 4 |

