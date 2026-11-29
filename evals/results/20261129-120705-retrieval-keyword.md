# Retrieval: keyword, 24 eval cases, 12 history records

- Recurring: hit@1 96%, hit@3 100%, MRR 0.98
- Lowest score of a true match: 0.24; highest score of a wrong match: 0.50
  (they overlap: no threshold separates true from wrong matches)

- At threshold 0.6: true match shown for 20 of 24 cases; a wrong match shown for 0 of 24

| Case | Scenario | Rank of true match | Its score | Best wrong score |
| --- | --- | --- | --- | --- |
| case-0001 | pb-sort-price | 1 | 0.92 | 0.19 |
| case-0002 | pb-sort-price | 1 | 0.92 | 0.15 |
| case-0003 | pb-tax-rounding | 1 | 0.92 | 0.21 |
| case-0004 | pb-tax-rounding | 1 | 0.92 | 0.17 |
| case-0005 | pb-cart-remove | 1 | 0.92 | 0.18 |
| case-0006 | pb-cart-remove | 1 | 0.92 | 0.17 |
| case-0007 | pb-checkout-validation | 1 | 0.93 | 0.26 |
| case-0008 | pb-checkout-validation | 1 | 0.93 | 0.23 |
| case-0009 | tb-checkout-locator | 1 | 0.93 | 0.44 |
| case-0010 | tb-checkout-locator | 1 | 0.93 | 0.39 |
| case-0011 | tb-confirmation-text | 1 | 0.92 | 0.21 |
| case-0012 | tb-confirmation-text | 1 | 0.92 | 0.17 |
| case-0013 | tb-sort-direction | 1 | 0.92 | 0.17 |
| case-0014 | tb-sort-direction | 1 | 0.92 | 0.17 |
| case-0015 | tb-password-typo | 1 | 0.93 | 0.50 |
| case-0016 | tb-password-typo | 1 | 0.93 | 0.50 |
| case-0017 | fl-cart-api-500 | 2 | 0.24 | 0.30 |
| case-0018 | fl-cart-api-500 | 1 | 0.24 | 0.15 |
| case-0019 | fl-slow-inventory | 1 | 0.54 | 0.35 |
| case-0020 | fl-slow-inventory | 1 | 0.50 | 0.34 |
| case-0021 | env-tax-rate-missing | 1 | 0.94 | 0.31 |
| case-0022 | env-tax-rate-missing | 1 | 0.94 | 0.31 |
| case-0023 | env-database-down | 1 | 0.94 | 0.50 |
| case-0024 | env-database-down | 1 | 0.94 | 0.50 |
