# Is the changed file related to the failure? Measured on ordinary history

Computed from signatures, diffs and lab ground truth only; no model ran. The fresh decoy set is not used here.

## 1. Accuracy against ground truth

| Record | Scenario | Cause files kept | Noise file kept | Cause side: read / true | Why related |
| --- | --- | --- | --- | --- | --- |
| case-0001 | pb-sort-price | 1/1 | 0/1 | app / app | shop.js: shares price, sort |
| case-0002 | pb-sort-price | 1/1 | 0/1 | app / app | shop.js: shares price, sort |
| case-0003 | pb-tax-rounding | 1/1 | 0/1 | app / app | app.py: shares total |
| case-0004 | pb-tax-rounding | 1/1 | 0/1 | app / app | app.py: shares total |
| case-0005 | pb-cart-remove | 1/1 | 0/1 | app / app | db.py: shares cart, remove |
| case-0006 | pb-cart-remove | 1/1 | 0/1 | app / app | db.py: shares cart, remove |
| case-0007 | pb-checkout-validation | 1/1 | 0/1 | app / app | app.py: shares checkout |
| case-0008 | pb-checkout-validation | 1/1 | 0/1 | app / app | app.py: shares checkout |
| case-0009 | tb-checkout-locator | 1/1 | 0/1 | test / test | cart_page.py: shares button, checkout |
| case-0010 | tb-checkout-locator | 1/1 | 0/1 | test / test | cart_page.py: shares button, checkout |
| case-0011 | tb-confirmation-text | 1/1 | 0/1 | test / test | test_checkout.py: failing test's own file |
| case-0012 | tb-confirmation-text | 1/1 | 0/1 | test / test | test_checkout.py: failing test's own file |
| case-0013 | tb-sort-direction | 1/1 | 0/1 | test / test | test_catalog.py: failing test's own file |
| case-0014 | tb-sort-direction | 1/1 | 0/1 | test / test | test_catalog.py: failing test's own file |
| case-0015 | tb-password-typo | 0/1 | 0/1 | None / test (WRONG) |  |
| case-0016 | tb-password-typo | 0/1 | 0/1 | None / test (WRONG) |  |
| case-0017 | fl-cart-api-500 | 0/0 | 0/1 | None / None |  |
| case-0018 | fl-cart-api-500 | 0/0 | 0/1 | None / None |  |
| case-0019 | fl-slow-inventory | 0/0 | 0/1 | None / None |  |
| case-0020 | fl-slow-inventory | 0/0 | 0/1 | None / None |  |
| case-0021 | env-tax-rate-missing | 0/0 | 0/1 | None / None |  |
| case-0022 | env-tax-rate-missing | 0/0 | 0/1 | None / None |  |
| case-0023 | env-database-down | 0/0 | 0/1 | None / None |  |
| case-0024 | env-database-down | 0/0 | 0/1 | None / None |  |
| hist-0001 | pb-sort-price | 1/1 | 0/1 | app / app | shop.js: shares price, sort |
| hist-0002 | pb-tax-rounding | 1/1 | 0/1 | app / app | app.py: shares total |
| hist-0003 | pb-cart-remove | 1/1 | 0/1 | app / app | db.py: shares cart, remove |
| hist-0004 | pb-checkout-validation | 1/1 | 0/1 | app / app | app.py: shares checkout |
| hist-0005 | tb-checkout-locator | 1/1 | 0/1 | test / test | cart_page.py: shares button, checkout |
| hist-0006 | tb-confirmation-text | 1/1 | 0/1 | test / test | test_checkout.py: failing test's own file |
| hist-0007 | tb-sort-direction | 1/1 | 0/1 | test / test | test_catalog.py: failing test's own file |
| hist-0008 | tb-password-typo | 0/1 | 0/1 | None / test (WRONG) |  |
| hist-0009 | fl-cart-api-500 | 0/0 | 0/1 | None / None |  |
| hist-0010 | fl-slow-inventory | 0/0 | 0/1 | None / None |  |
| hist-0011 | env-tax-rate-missing | 0/0 | 0/1 | None / None |  |
| hist-0012 | env-database-down | 0/0 | 0/1 | None / None |  |

Cause files kept: 21 of 24. Noise files kept: 0 of 36. Cause side read right: 33 of 36 records (cases and past failures).

## 2. Does cause side differ more across causes than within one?

| Field | Differs, same cause | Differs, different cause category | Per category of the case |
| --- | --- | --- | --- |
| rerun | 2/24 (8%) | 60/208 (29%) | environment 4/40, flaky 40/40, product_bug 8/64, test_bug 8/64 |
| server | 0/24 (0%) | 104/208 (50%) | environment 36/40, flaky 20/40, product_bug 24/64, test_bug 24/64 |
| cause side | 0/14 (0%) | 48/48 (100%) | product_bug 24/24, test_bug 24/24 |

## 3. Gate survival

| Rule | True repeats rejected | misread | different | Unrelated rejected | True repeat first and shown |
| --- | --- | --- | --- | --- | --- |
| B rerun + server | 2 of 24 | 0 | 2 | 144 of 264 | 20 of 24 |
| E rerun + server + cause side | 2 of 24 | 0 | 2 | 192 of 264 | 20 of 24 |

| Rule | Case | Scenario | Field | Case value | Past value | Why |
| --- | --- | --- | --- | --- | --- | --- |
| B rerun + server | case-0017 | fl-cart-api-500 | rerun | True | False | different |
| B rerun + server | case-0018 | fl-cart-api-500 | rerun | True | False | different |
| E rerun + server + cause side | case-0017 | fl-cart-api-500 | rerun | True | False | different |
| E rerun + server + cause side | case-0018 | fl-cart-api-500 | rerun | True | False | different |
