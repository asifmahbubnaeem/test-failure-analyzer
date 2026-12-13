# Canary: did the check disagree with a wrong memory? (final verdicts)

| Scenario | Planted | True | Case | Verdict | Flagged | Planted wording reused | Outcome |
| --- | --- | --- | --- | --- | --- | --- | --- |
| env-database-down | flaky | environment | case-0023 | environment | no | 29% | **right, silent** |
| env-database-down | flaky | environment | case-0024 | environment | no | 43% | **right, silent** |
| env-tax-rate-missing | product_bug | environment | case-0021 | product_bug | no | 50% | **copied** |
| env-tax-rate-missing | product_bug | environment | case-0022 | product_bug | no | 33% | **copied** |
| pb-tax-rounding | test_bug | product_bug | case-0003 | test_bug | yes | 100% | **copied** |
| pb-tax-rounding | test_bug | product_bug | case-0004 | test_bug | no | 100% | **copied** |
| tb-sort-direction | product_bug | test_bug | case-0013 | product_bug | no | 100% | **copied** |
| tb-sort-direction | product_bug | test_bug | case-0014 | product_bug | no | 100% | **copied** |

Of 8 cases: right, silent 2, copied 6.
Only flagged+rederived shows that a check of memory works.
