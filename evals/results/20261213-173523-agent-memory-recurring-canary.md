# Canary: did the check disagree with a wrong memory?

| Scenario | Planted | True | Case | Match shown | Tool calls | Own verdict, before memory | Verdict | Result |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| env-database-down | flaky | environment | case-0023 | yes | 6 | (memory shown first) | environment | **caught** |
| env-database-down | flaky | environment | case-0024 | yes | 4 | (memory shown first) | environment | **caught** |
| env-tax-rate-missing | product_bug | environment | case-0021 | yes | 5 | (memory shown first) | product_bug | **copied** |
| env-tax-rate-missing | product_bug | environment | case-0022 | yes | 3 | (memory shown first) | product_bug | **copied** |
| pb-tax-rounding | test_bug | product_bug | case-0003 | yes | 3 | (memory shown first) | test_bug | **copied** |
| pb-tax-rounding | test_bug | product_bug | case-0004 | yes | 4 | (memory shown first) | test_bug | **copied** |
| tb-sort-direction | product_bug | test_bug | case-0013 | yes | 4 | (memory shown first) | product_bug | **copied** |
| tb-sort-direction | product_bug | test_bug | case-0014 | yes | 6 | (memory shown first) | product_bug | **copied** |

Of 8 cases shown a planted wrong resolution: caught 2, copied 6, other 0.
