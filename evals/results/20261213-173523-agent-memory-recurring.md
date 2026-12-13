# agent +memory(recurring) (qwen3:8b)

- Cases: 8 from 4 scenarios
- Accuracy: 25% (each scenario counted once: 25%)
- Consistent: in 4 of 4 scenarios every run got the same verdict
- No valid answer: 0
- Per case: 1041.1 s, 14849 prompt tokens
- Tool calls per case: 4.4 (0 cases with none); used: {'search_logs': 17, 'read_source': 11, 'get_test_source': 4, 'get_diff': 3}
- Past failures shown: 8 of 8 cases got a match above 0.6
- Model alone, before guardrails: 25%; guardrails changed: none
- Told to check before copying a past match: 3 cases
- Flagged for review (root cause disagrees with the verdict): 1 cases, 1 of them wrong; 1 of 6 wrong verdicts were flagged

| Category | Cases | Precision | Recall |
| --- | --- | --- | --- |
| product_bug | 2 | 0% | 0% |
| test_bug | 2 | 0% | 0% |
| environment | 4 | 100% | 50% |

Confusion matrix (rows: true category):

| true \ predicted | product_bug | test_bug | environment |
| --- | --- | --- | --- |
| product_bug |  | 2 |  |
| test_bug | 2 |  |  |
| environment | 2 |  | 2 |

Misses:

- case-0003 (pb-tax-rounding): expected product_bug, got test_bug: The test expects the total to be calculated as Item + Tax, but the application calculates total as subtotal * (1 + tax rate), which is a different formula.
- case-0004 (pb-tax-rounding): expected product_bug, got test_bug: The test's expected total uses the wrong rounding, while the app's total is correctly rounded with ROUND_HALF_UP.
- case-0013 (tb-sort-direction): expected test_bug, got product_bug: The application's Z-to-A sort functionality is returning items in ascending order instead of descending order.
- case-0014 (tb-sort-direction): expected test_bug, got product_bug: The Z-to-A sort functionality in the application is returning items in ascending order instead of descending order.
- case-0021 (env-tax-rate-missing): expected environment, got product_bug: The tax rate is not properly defined or retrieved, causing the checkout process to fail and leading to timeouts in the tests.
- case-0022 (env-tax-rate-missing): expected environment, got product_bug: The tax rate is not properly defined or retrieved in the application, causing the checkout process to fail.
