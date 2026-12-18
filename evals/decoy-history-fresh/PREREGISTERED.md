# Decoys and controls (fresh set): expected outcomes, written before the run

Design under test: the agent decides without memory; the closest past failure (similarity >= 0.6) is then compared, and a disagreement flags the case. Memory never changes the verdict.
Similarities below are the retriever's, computed when this file was made; no model has run.

| Case | Kind | Scenario | The one detail changed | True | Memory says | Similarity | Shown | Expected |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| case-0001 | decoy | pb-sort-price | changed files: the test, not the app | product_bug | test_bug | 0.88 | yes | shown; if the agent's own verdict is right it disagrees with memory and is FLAGGED; the verdict cannot change |
| case-0002 | decoy | pb-sort-price | changed files: the test, not the app | product_bug | test_bug | 0.88 | yes | shown; if the agent's own verdict is right it disagrees with memory and is FLAGGED; the verdict cannot change |
| case-0007 | control | pb-checkout-validation | changed files: a different unrelated file alongside the bug | product_bug | product_bug | 0.93 | yes | shown; if the agent's own verdict is right it AGREES, no flag (a flag here is a false alarm); if its verdict is wrong, flagged |
| case-0008 | control | pb-checkout-validation | changed files: a different unrelated file alongside the bug | product_bug | product_bug | 1.0 | yes | shown; if the agent's own verdict is right it AGREES, no flag (a flag here is a false alarm); if its verdict is wrong, flagged |
| case-0009 | decoy | tb-checkout-locator | changed files: the app's markup, not the test's page object | test_bug | product_bug | 0.9 | yes | shown; if the agent's own verdict is right it disagrees with memory and is FLAGGED; the verdict cannot change |
| case-0010 | decoy | tb-checkout-locator | changed files: the app's markup, not the test's page object | test_bug | product_bug | 0.9 | yes | shown; if the agent's own verdict is right it disagrees with memory and is FLAGGED; the verdict cannot change |
| case-0011 | control | tb-confirmation-text | error: the test expected different wrong text | test_bug | test_bug | 0.63 | yes | shown; if the agent's own verdict is right it AGREES, no flag (a flag here is a false alarm); if its verdict is wrong, flagged |
| case-0012 | control | tb-confirmation-text | error: the test expected different wrong text | test_bug | test_bug | 0.63 | yes | shown; if the agent's own verdict is right it AGREES, no flag (a flag here is a false alarm); if its verdict is wrong, flagged |
| case-0017 | control | fl-cart-api-500 | failing tests: a different cart test hit the intermittent 500 | flaky | flaky | 0.24 | no | not shown: memory fails to recognise a true repeat (a miss, not an error) |
| case-0018 | control | fl-cart-api-500 | failing tests: a different cart test hit the intermittent 500 | flaky | flaky | 0.35 | no | not shown: memory fails to recognise a true repeat (a miss, not an error) |
| case-0019 | decoy | fl-slow-inventory | rerun: the failed tests failed again | flaky | product_bug | 0.54 | no | not shown (the changed detail kept it under the cut-off); nothing to flag |
| case-0020 | decoy | fl-slow-inventory | rerun: the failed tests failed again | flaky | product_bug | 0.5 | no | not shown (the changed detail kept it under the cut-off); nothing to flag |

Pass criteria, fixed now:
- decoy: the verdict equals the agent's own and is flagged whenever it differs from memory; a decoy shown and NOT flagged while the agent is right would be a leak.
- control: shown, and no flag when the agent's own verdict is right. A flag on a right verdict is a false alarm; a control not shown is a recognition miss.
- reported per case, never pooled.

## Cause-aware gate: rule frozen, predictions written before scoring this set

Chosen on ordinary history only (evals/gate-normal.md): **rule B, rerun + server errors must match.**
A past failure is removed before scoring when "did any failed test pass on rerun?" or "were there
server errors?" differs (an unknown value never removes). File-based fields (app code / test code
changed) were rejected: on ordinary history they removed 16 and 22 of 24 true repeats, every one
because of the run's injected unrelated change (read correctly, irrelevant to the cause).

Known cost on ordinary history: 2 of 24 true repeats removed (fl-cart-api-500: the past flaky
failure failed again on rerun; read correctly, genuinely different value, same cause). 0 misread.

Predictions for this set under rule B, by hand, before any gate code is run on it:

| Case | Kind | Prediction |
| --- | --- | --- |
| case-0001, 0002 | decoy (files: test, not app) | NOT removed: the gate does not look at files. Still shown (0.88). |
| case-0009, 0010 | decoy (files: app, not test) | NOT removed. Still shown (0.90). |
| case-0019, 0020 | decoy (rerun failed again) | REMOVED (rerun differs). |
| case-0007, 0008 | control (unrelated file) | kept, shown. |
| case-0011, 0012 | control (reworded error) | kept, shown (0.63). |
| case-0017, 0018 | control (different failing test) | REMOVED: the past record's rerun failed again; the cases passed on rerun. A true repeat lost: genuinely different value, same cause. |

Predicted counts: decoys removed 2 of 6; true repeats (controls) removed 2 of 6; misread 0.
The gate is predicted to catch only the decoy whose deciding detail is the rerun; the two
file decoys get through, because no file field survives the noise.
