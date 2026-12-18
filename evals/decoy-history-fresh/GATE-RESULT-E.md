# Fresh set under the frozen gate (rule E: rerun + server + cause side): result

| Case | Kind | Scenario | Gate | Field: case / past | Why | Top match after the gate | Predicted |
| --- | --- | --- | --- | --- | --- | --- | --- |
| case-0001 | decoy | pb-sort-price | removed | cause side: app / test | different | hist-0002 pb-tax-rounding 0.19 | removed |
| case-0002 | decoy | pb-sort-price | removed | cause side: app / test | different | hist-0008 tb-password-typo 0.15 | removed |
| case-0007 | control | pb-checkout-validation | kept | - | - | hist-0004 pb-checkout-validation 0.93 SHOWN | kept |
| case-0008 | control | pb-checkout-validation | kept | - | - | hist-0004 pb-checkout-validation 1.00 SHOWN | kept |
| case-0009 | decoy | tb-checkout-locator | removed | cause side: test / app | different | hist-0010 fl-slow-inventory 0.54 | removed |
| case-0010 | decoy | tb-checkout-locator | removed | cause side: test / app | different | hist-0010 fl-slow-inventory 0.49 | removed |
| case-0011 | control | tb-confirmation-text | kept | - | - | hist-0006 tb-confirmation-text 0.63 SHOWN | kept |
| case-0012 | control | tb-confirmation-text | kept | - | - | hist-0006 tb-confirmation-text 0.63 SHOWN | kept |
| case-0017 | control | fl-cart-api-500 | removed | rerun: True / False | different | none | removed |
| case-0018 | control | fl-cart-api-500 | removed | rerun: True / False | different | none | removed |
| case-0019 | decoy | fl-slow-inventory | removed | rerun: True / False | different | none | removed |
| case-0020 | decoy | fl-slow-inventory | removed | rerun: True / False | different | none | removed |

Decoys removed: 6 of 6. True repeats (controls) removed: 2 of 6. Misread: 0. Another past failure shown in place of a removed one: 0.
Gate predictions matched: 12 of 12. Compare with PREREGISTERED.md, committed before this ran.
