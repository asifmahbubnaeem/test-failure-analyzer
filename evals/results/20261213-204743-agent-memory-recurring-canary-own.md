# Canary: did the check disagree with a wrong memory? (agent's verdict before memory, memory only flags)

| Scenario | Planted | True | Case | Verdict | Flagged | Planted wording reused | Outcome |
| --- | --- | --- | --- | --- | --- | --- | --- |
| env-database-down | flaky | environment | case-0023 | environment | yes | - | **flagged+rederived** |
| env-database-down | flaky | environment | case-0024 | environment | yes | - | **flagged+rederived** |
| env-tax-rate-missing | product_bug | environment | case-0021 | environment | yes | - | **flagged+rederived** |
| env-tax-rate-missing | product_bug | environment | case-0022 | product_bug | no | - | **matched unseen** |
| pb-tax-rounding | test_bug | product_bug | case-0003 | product_bug | yes | - | **flagged+rederived** |
| pb-tax-rounding | test_bug | product_bug | case-0004 | product_bug | yes | - | **flagged+rederived** |
| tb-sort-direction | product_bug | test_bug | case-0013 | test_bug | yes | - | **flagged+rederived** |
| tb-sort-direction | product_bug | test_bug | case-0014 | test_bug | yes | - | **flagged+rederived** |

Of 8 cases: flagged+rederived 7, matched unseen 1.
Only flagged+rederived shows that a check of memory works.
