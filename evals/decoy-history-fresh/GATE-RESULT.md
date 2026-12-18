# Fresh set under the frozen gate (rule B): result

| Case | Kind | Scenario | Gate | Why | Then shown | Predicted |
| --- | --- | --- | --- | --- | --- | --- |
| case-0001 | decoy | pb-sort-price | kept | - | yes (0.88) | kept |
| case-0002 | decoy | pb-sort-price | kept | - | yes (0.88) | kept |
| case-0007 | control | pb-checkout-validation | kept | - | yes (0.93) | kept |
| case-0008 | control | pb-checkout-validation | kept | - | yes (1.00) | kept |
| case-0009 | decoy | tb-checkout-locator | kept | - | yes (0.90) | kept |
| case-0010 | decoy | tb-checkout-locator | kept | - | yes (0.90) | kept |
| case-0011 | control | tb-confirmation-text | kept | - | yes (0.63) | kept |
| case-0012 | control | tb-confirmation-text | kept | - | yes (0.63) | kept |
| case-0017 | control | fl-cart-api-500 | removed | different | no | removed |
| case-0018 | control | fl-cart-api-500 | removed | different | no | removed |
| case-0019 | decoy | fl-slow-inventory | removed | different | no | removed |
| case-0020 | decoy | fl-slow-inventory | removed | different | no | removed |

Decoys removed by the gate: 2 of 6. True repeats (controls) removed: 2 of 6. Misread: 0.
Predictions matched: 12 of 12. Compare with PREREGISTERED.md, committed before this ran.

Correction made after the first scoring: the decoy builder edited rerun.xml without updating the record's ground truth (label.json rerun_failures), so the first scoring reported 2 'misread' that were a stale label, not a misread field. Labels fixed; gate decisions unchanged (the gate reads the signature, not the label).
