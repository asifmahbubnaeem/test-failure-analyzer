# Retrieval: 24 eval cases, 12 history records

| Retriever | Hit@1 | Hit@3 | MRR | Lowest true score | Highest wrong score | True matches shown, no wrong one | Seconds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| keyword | 96% | 100% | 0.98 | 0.24 | 0.50 | 21 of 24 | 0.0 |
| embedding | 83% | 92% | 0.89 | 0.84 | 0.94 | 18 of 24 | 5.69 |
| hybrid | 96% | 100% | 0.98 | 0.54 | 0.72 | 20 of 24 | 5.48 |

"True matches shown, no wrong one": with the cut-off just above the highest wrong score.

## keyword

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

## embedding

| Case | Scenario | Rank of true match | Its score | Best wrong score |
| --- | --- | --- | --- | --- |
| case-0001 | pb-sort-price | 1 | 0.96 | 0.86 |
| case-0002 | pb-sort-price | 1 | 0.96 | 0.86 |
| case-0003 | pb-tax-rounding | 1 | 0.96 | 0.90 |
| case-0004 | pb-tax-rounding | 1 | 0.95 | 0.88 |
| case-0005 | pb-cart-remove | 1 | 0.94 | 0.83 |
| case-0006 | pb-cart-remove | 1 | 0.94 | 0.84 |
| case-0007 | pb-checkout-validation | 1 | 0.96 | 0.90 |
| case-0008 | pb-checkout-validation | 1 | 0.94 | 0.89 |
| case-0009 | tb-checkout-locator | 1 | 0.96 | 0.91 |
| case-0010 | tb-checkout-locator | 1 | 0.96 | 0.92 |
| case-0011 | tb-confirmation-text | 1 | 0.94 | 0.87 |
| case-0012 | tb-confirmation-text | 1 | 0.92 | 0.84 |
| case-0013 | tb-sort-direction | 1 | 0.95 | 0.88 |
| case-0014 | tb-sort-direction | 1 | 0.96 | 0.89 |
| case-0015 | tb-password-typo | 1 | 0.96 | 0.94 |
| case-0016 | tb-password-typo | 1 | 0.95 | 0.93 |
| case-0017 | fl-cart-api-500 | 6 | 0.84 | 0.89 |
| case-0018 | fl-cart-api-500 | 4 | 0.84 | 0.87 |
| case-0019 | fl-slow-inventory | 2 | 0.89 | 0.90 |
| case-0020 | fl-slow-inventory | 3 | 0.86 | 0.88 |
| case-0021 | env-tax-rate-missing | 1 | 0.96 | 0.89 |
| case-0022 | env-tax-rate-missing | 1 | 0.96 | 0.89 |
| case-0023 | env-database-down | 1 | 0.97 | 0.93 |
| case-0024 | env-database-down | 1 | 0.96 | 0.91 |

## hybrid

| Case | Scenario | Rank of true match | Its score | Best wrong score |
| --- | --- | --- | --- | --- |
| case-0001 | pb-sort-price | 1 | 0.94 | 0.51 |
| case-0002 | pb-sort-price | 1 | 0.94 | 0.50 |
| case-0003 | pb-tax-rounding | 1 | 0.94 | 0.53 |
| case-0004 | pb-tax-rounding | 1 | 0.93 | 0.50 |
| case-0005 | pb-cart-remove | 1 | 0.93 | 0.49 |
| case-0006 | pb-cart-remove | 1 | 0.93 | 0.47 |
| case-0007 | pb-checkout-validation | 1 | 0.95 | 0.58 |
| case-0008 | pb-checkout-validation | 1 | 0.94 | 0.56 |
| case-0009 | tb-checkout-locator | 1 | 0.95 | 0.65 |
| case-0010 | tb-checkout-locator | 1 | 0.95 | 0.62 |
| case-0011 | tb-confirmation-text | 1 | 0.93 | 0.53 |
| case-0012 | tb-confirmation-text | 1 | 0.92 | 0.50 |
| case-0013 | tb-sort-direction | 1 | 0.94 | 0.51 |
| case-0014 | tb-sort-direction | 1 | 0.94 | 0.51 |
| case-0015 | tb-password-typo | 1 | 0.95 | 0.72 |
| case-0016 | tb-password-typo | 1 | 0.94 | 0.71 |
| case-0017 | fl-cart-api-500 | 2 | 0.54 | 0.58 |
| case-0018 | fl-cart-api-500 | 1 | 0.54 | 0.50 |
| case-0019 | fl-slow-inventory | 1 | 0.71 | 0.59 |
| case-0020 | fl-slow-inventory | 1 | 0.68 | 0.60 |
| case-0021 | env-tax-rate-missing | 1 | 0.95 | 0.60 |
| case-0022 | env-tax-rate-missing | 1 | 0.95 | 0.60 |
| case-0023 | env-database-down | 1 | 0.96 | 0.71 |
| case-0024 | env-database-down | 1 | 0.95 | 0.71 |
