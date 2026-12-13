# agent +memory(recurring, after) (qwen3:8b)

- Cases: 8 from 4 scenarios
- Accuracy: 25% (each scenario counted once: 25%)
- Consistent: in 4 of 4 scenarios every run got the same verdict
- No valid answer: 0
- Per case: 1086.1 s, 17056 prompt tokens
- Tool calls per case: 5.2 (0 cases with none); used: {'read_source': 14, 'get_test_source': 10, 'search_logs': 9, 'get_diff': 3, 'get_app_log_summary': 3, 'get_rerun_result': 2, 'list_changed_files': 1}
- Past failures shown: 8 of 8 cases got a match above 0.6
- Model alone, before guardrails: 25%; guardrails changed: none
- Memory compared after the agent's own verdict: agreed 1, disagreed 7 (then switched to the past answer 5, kept its own 2)
- Flagged for review (root cause disagrees with the verdict): 7 cases, 5 of them wrong; 5 of 6 wrong verdicts were flagged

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

- case-0003 (pb-tax-rounding): expected product_bug, got test_bug: The test expects the total to be the sum of subtotal and tax, but the application's calculation method uses a different rounding approach, leading to a mismatch.
- case-0004 (pb-tax-rounding): expected product_bug, got test_bug: The test expects a total that does not match the application's rounding logic, which is correct.
- case-0013 (tb-sort-direction): expected test_bug, got product_bug: The application's Z-to-A sort is returning items in ascending order instead of descending order.
- case-0014 (tb-sort-direction): expected test_bug, got product_bug: The Z-to-A sort functionality in the application is returning items in ascending order instead of descending order.
- case-0021 (env-tax-rate-missing): expected environment, got product_bug: The tax calculation code is crashing with a KeyError due to missing or incorrect 'TAX_RATE' configuration, causing the checkout process to fail.
- case-0022 (env-tax-rate-missing): expected environment, got product_bug: The TAX_RATE is not properly defined in the application's configuration, leading to server errors when accessing /checkout-step-two.html.
