# First decoy set under rule E (already seen, so not a blind test)

| Case | Kind | Scenario | Gate | Field: case / past | Why | Planted shown after the gate | Planted's related files |
| --- | --- | --- | --- | --- | --- | --- | --- |
| case-0003 | decoy | pb-tax-rounding | removed | cause side: app / test | different | no | test_checkout.py (failing test's own file) |
| case-0004 | decoy | pb-tax-rounding | removed | cause side: app / test | different | no | test_checkout.py (failing test's own file) |
| case-0005 | control | pb-cart-remove | kept | - | - | yes | db.py (shares cart, remove) |
| case-0006 | control | pb-cart-remove | kept | - | - | yes | db.py (shares cart, remove) |
| case-0013 | decoy | tb-sort-direction | removed | cause side: test / app | different | no | shop.js (shares name, sort, sorted) |
| case-0014 | decoy | tb-sort-direction | removed | cause side: test / app | different | no | shop.js (shares name, sort, sorted) |
| case-0015 | control | tb-password-typo | kept | - | - | no | none found |
| case-0016 | control | tb-password-typo | kept | - | - | no | none found |
| case-0021 | control | env-tax-rate-missing | kept | - | - | yes | none found |
| case-0022 | control | env-tax-rate-missing | kept | - | - | yes | none found |
| case-0023 | decoy | env-database-down | removed | rerun: False / True | different | no | none found |
| case-0024 | decoy | env-database-down | removed | rerun: False / True | different | no | none found |

Decoys removed: 6 of 6. True repeats (controls) removed: 0 of 6. Misread: 0.
