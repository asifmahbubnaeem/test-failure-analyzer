# Replay: root-cause check on recorded verdicts

## agent: 20261129-104856-agent.json

- Accuracy with the week 3 guardrails: 18/24 (75%)
- With the root-cause check added: 17/24 (71%)

| Case | Expected | Model said | Root cause reads as | Now | Effect |
| --- | --- | --- | --- | --- | --- |
| case-0013 | test_bug | test_bug | product_bug | product_bug | broke |

## agent +memory(new): 20261129-232032-agent-memory-new-merged.json

- Accuracy with the week 3 guardrails: 20/24 (83%)
- With the root-cause check added: 21/24 (88%)

| Case | Expected | Model said | Root cause reads as | Now | Effect |
| --- | --- | --- | --- | --- | --- |
| case-0008 | product_bug | test_bug | product_bug | product_bug | fixed |

## agent +memory(recurring): 20261205-215507-agent-memory-recurring-merged.json

- Accuracy with the week 3 guardrails: 24/24 (100%)
- With the root-cause check added: 23/24 (96%)

| Case | Expected | Model said | Root cause reads as | Now | Effect |
| --- | --- | --- | --- | --- | --- |
| case-0008 | product_bug | product_bug | test_bug | test_bug | broke |

66 root-cause questions in 713 s.
