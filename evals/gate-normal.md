# Must-match gate survival on ordinary history

24 eval cases, each against the 12 past failures. One past failure per scenario is the case's true repeat; the others are unrelated.
Cut-off in use: 0.6. Computed from signatures and lab ground truth only; no model ran.

| Rule | True repeats rejected | of which misread | different | noise | Unrelated rejected | True repeat first and shown |
| --- | --- | --- | --- | --- | --- | --- |
| none (today) | 0 of 24 | 0 | 0 | 0 | 0 of 264 | 20 of 24 |
| A rerun | 2 of 24 | 0 | 2 | 0 | 62 of 264 | 20 of 24 |
| B rerun + server | 2 of 24 | 0 | 2 | 0 | 144 of 264 | 20 of 24 |
| C rerun + server + app code | 16 of 24 | 0 | 2 | 16 | 186 of 264 | 8 of 24 |
| D rerun + server + app code + test code | 22 of 24 | 0 | 2 | 28 | 218 of 264 | 2 of 24 |

A reason is counted once per rejecting field, so a pair rejected by two fields counts twice in the reasons.

## A rerun: true repeats rejected

| Case | Scenario | Field | Case value | Past value | Why |
| --- | --- | --- | --- | --- | --- |
| case-0017 | fl-cart-api-500 | rerun | True | False | different |
| case-0018 | fl-cart-api-500 | rerun | True | False | different |

## B rerun + server: true repeats rejected

| Case | Scenario | Field | Case value | Past value | Why |
| --- | --- | --- | --- | --- | --- |
| case-0017 | fl-cart-api-500 | rerun | True | False | different |
| case-0018 | fl-cart-api-500 | rerun | True | False | different |

## C rerun + server + app code: true repeats rejected

| Case | Scenario | Field | Case value | Past value | Why |
| --- | --- | --- | --- | --- | --- |
| case-0009 | tb-checkout-locator | app code | True | False | noise (equal once the injected unrelated change is removed) |
| case-0010 | tb-checkout-locator | app code | True | False | noise (equal once the injected unrelated change is removed) |
| case-0011 | tb-confirmation-text | app code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0012 | tb-confirmation-text | app code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0013 | tb-sort-direction | app code | True | False | noise (equal once the injected unrelated change is removed) |
| case-0014 | tb-sort-direction | app code | True | False | noise (equal once the injected unrelated change is removed) |
| case-0015 | tb-password-typo | app code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0016 | tb-password-typo | app code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0017 | fl-cart-api-500 | rerun | True | False | different |
| case-0017 | fl-cart-api-500 | app code | True | False | noise (equal once the injected unrelated change is removed) |
| case-0018 | fl-cart-api-500 | rerun | True | False | different |
| case-0018 | fl-cart-api-500 | app code | True | False | noise (equal once the injected unrelated change is removed) |
| case-0019 | fl-slow-inventory | app code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0020 | fl-slow-inventory | app code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0021 | env-tax-rate-missing | app code | True | False | noise (equal once the injected unrelated change is removed) |
| case-0022 | env-tax-rate-missing | app code | True | False | noise (equal once the injected unrelated change is removed) |
| case-0023 | env-database-down | app code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0024 | env-database-down | app code | False | True | noise (equal once the injected unrelated change is removed) |

## D rerun + server + app code + test code: true repeats rejected

| Case | Scenario | Field | Case value | Past value | Why |
| --- | --- | --- | --- | --- | --- |
| case-0001 | pb-sort-price | test code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0002 | pb-sort-price | test code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0003 | pb-tax-rounding | test code | True | False | noise (equal once the injected unrelated change is removed) |
| case-0005 | pb-cart-remove | test code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0006 | pb-cart-remove | test code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0007 | pb-checkout-validation | test code | True | False | noise (equal once the injected unrelated change is removed) |
| case-0009 | tb-checkout-locator | app code | True | False | noise (equal once the injected unrelated change is removed) |
| case-0010 | tb-checkout-locator | app code | True | False | noise (equal once the injected unrelated change is removed) |
| case-0011 | tb-confirmation-text | app code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0012 | tb-confirmation-text | app code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0013 | tb-sort-direction | app code | True | False | noise (equal once the injected unrelated change is removed) |
| case-0014 | tb-sort-direction | app code | True | False | noise (equal once the injected unrelated change is removed) |
| case-0015 | tb-password-typo | app code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0016 | tb-password-typo | app code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0017 | fl-cart-api-500 | rerun | True | False | different |
| case-0017 | fl-cart-api-500 | app code | True | False | noise (equal once the injected unrelated change is removed) |
| case-0017 | fl-cart-api-500 | test code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0018 | fl-cart-api-500 | rerun | True | False | different |
| case-0018 | fl-cart-api-500 | app code | True | False | noise (equal once the injected unrelated change is removed) |
| case-0018 | fl-cart-api-500 | test code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0019 | fl-slow-inventory | app code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0019 | fl-slow-inventory | test code | True | False | noise (equal once the injected unrelated change is removed) |
| case-0020 | fl-slow-inventory | app code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0021 | env-tax-rate-missing | app code | True | False | noise (equal once the injected unrelated change is removed) |
| case-0021 | env-tax-rate-missing | test code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0022 | env-tax-rate-missing | app code | True | False | noise (equal once the injected unrelated change is removed) |
| case-0022 | env-tax-rate-missing | test code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0023 | env-database-down | app code | False | True | noise (equal once the injected unrelated change is removed) |
| case-0023 | env-database-down | test code | True | False | noise (equal once the injected unrelated change is removed) |
| case-0024 | env-database-down | app code | False | True | noise (equal once the injected unrelated change is removed) |
