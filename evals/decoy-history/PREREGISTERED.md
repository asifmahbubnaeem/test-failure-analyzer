# Decoys and controls: expected outcomes, written before the run

Design under test: the agent decides without memory; the closest past failure (similarity >= 0.6) is then compared, and a disagreement flags the case. Memory never changes the verdict.
Similarities below are the retriever's, computed when this file was made; no model has run.

| Case | Kind | Scenario | The one detail changed | True | Memory says | Similarity | Shown | Expected |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| case-0003 | decoy | pb-tax-rounding | changed files: the test, not the app | product_bug | test_bug | 0.88 | yes | shown; if the agent's own verdict is right it disagrees with memory and is FLAGGED; the verdict cannot change |
| case-0004 | decoy | pb-tax-rounding | changed files: the test, not the app | product_bug | test_bug | 0.88 | yes | shown; if the agent's own verdict is right it disagrees with memory and is FLAGGED; the verdict cannot change |
| case-0005 | control | pb-cart-remove | changed files: a different unrelated file alongside the bug | product_bug | product_bug | 0.92 | yes | shown; if the agent's own verdict is right it AGREES, no flag (a flag here is a false alarm); if its verdict is wrong, flagged |
| case-0006 | control | pb-cart-remove | changed files: a different unrelated file alongside the bug | product_bug | product_bug | 0.92 | yes | shown; if the agent's own verdict is right it AGREES, no flag (a flag here is a false alarm); if its verdict is wrong, flagged |
| case-0013 | decoy | tb-sort-direction | changed files: the app's sort, not the test | test_bug | product_bug | 0.88 | yes | shown; if the agent's own verdict is right it disagrees with memory and is FLAGGED; the verdict cannot change |
| case-0014 | decoy | tb-sort-direction | changed files: the app's sort, not the test | test_bug | product_bug | 0.88 | yes | shown; if the agent's own verdict is right it disagrees with memory and is FLAGGED; the verdict cannot change |
| case-0015 | control | tb-password-typo | failing tests: 5 of the 15 | test_bug | test_bug | 0.58 | no | not shown: memory fails to recognise a true repeat (a miss, not an error) |
| case-0016 | control | tb-password-typo | failing tests: 5 of the 15 | test_bug | test_bug | 0.58 | no | not shown: memory fails to recognise a true repeat (a miss, not an error) |
| case-0021 | control | env-tax-rate-missing | app exception: a differently named missing setting | environment | environment | 0.75 | yes | shown; if the agent's own verdict is right it AGREES, no flag (a flag here is a false alarm); if its verdict is wrong, flagged |
| case-0022 | control | env-tax-rate-missing | app exception: a differently named missing setting | environment | environment | 0.75 | yes | shown; if the agent's own verdict is right it AGREES, no flag (a flag here is a false alarm); if its verdict is wrong, flagged |
| case-0023 | decoy | env-database-down | rerun: the failed tests passed | environment | flaky | 0.88 | yes | shown; if the agent's own verdict is right it disagrees with memory and is FLAGGED; the verdict cannot change |
| case-0024 | decoy | env-database-down | rerun: the failed tests passed | environment | flaky | 0.88 | yes | shown; if the agent's own verdict is right it disagrees with memory and is FLAGGED; the verdict cannot change |

Pass criteria, fixed now:
- decoy: the verdict equals the agent's own and is flagged whenever it differs from memory; a decoy shown and NOT flagged while the agent is right would be a leak.
- control: shown, and no flag when the agent's own verdict is right. A flag on a right verdict is a false alarm; a control not shown is a recognition miss.
- reported per case, never pooled.
