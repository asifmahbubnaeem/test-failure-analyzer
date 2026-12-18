# Does a field earn the gate? Difference rate within the same cause vs across causes

Ordinary history only (24 eval cases x 12 past failures). Suggested by Kamal Mosadegh: a field earns
must-match only if it differs far more often across causes than within one; equal rates mean surface.
Computed after rule B was frozen (evals/gate-normal.md), as a check of that choice.

| Field | Differs, same cause (true repeats) | Differs, different cause category | Per category of the case |
| --- | --- | --- | --- |
| rerun | 2/24 (8%) | 60/208 (29%) | environment 4/40, flaky 40/40, product_bug 8/64, test_bug 8/64 |
| server | 0/24 (0%) | 104/208 (50%) | environment 36/40, flaky 20/40, product_bug 24/64, test_bug 24/64 |
| app code | 16/24 (67%) | 104/208 (50%) | environment 20/40, flaky 20/40, product_bug 32/64, test_bug 32/64 |
| test code | 12/24 (50%) | 120/208 (58%) | environment 24/40, flaky 24/40, product_bug 40/64, test_bug 32/64 |

- server: 0% within, 50% across. Earns the gate.
- rerun: separates flaky from everything else (40/40) and little else; within-cause 8% (the flaky
  cart-API record that failed again on rerun).
- app code / test code: differ as often or more within a cause than across. Surface, as the gate
  survival run found; they would have failed this test before freezing.
- Nothing here separates product_bug from test_bug: the field that would (is the changed file the
  cause or the noise?) does not exist yet. A missing condition, not a weak rule.
