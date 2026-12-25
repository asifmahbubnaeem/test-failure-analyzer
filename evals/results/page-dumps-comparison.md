# Page dumps: does seeing the page help? (suggested by Remy Calder)

qwen3:8b, no memory, code 560917d, on the v3 lab cases (tfa-failure-lab/cases-v3: the same 24
scenarios and unrelated changes as v2, collected again with a text dump of each failed test's page).
Every case run twice, with and without the dumps (`--no-page-dumps`), in alternating parts that mix
the categories. Merged: with `20261221-114732-agent-merged`, without `20261221-143143-agent-merged`.

| | With page dumps | Without |
| --- | --- | --- |
| Right | 21 of 24 | 21 of 24 |
| Product bugs / test bugs / flaky / environment | 6/8, 7/8, 4/4, 4/4 | 6/8, 7/8, 4/4, 4/4 |
| Wrong | case-0006, 0008, 0015 | case-0001, 0008, 0011 |
| Minutes per case | 17.2 | 15.8 |

The verdict differs on 4 cases, two each way:

| Case | True | With dumps | Without | What happened |
| --- | --- | --- | --- | --- |
| case-0001 | product bug | right | test bug | |
| case-0011 | test bug | right | product bug | with the dump the evidence quotes the page ("Visible text: Thank you for your order!") |
| case-0006 | product bug | test bug | right | the dump shows the item still in the cart; the agent took it as the whole story and never opened the diff |
| case-0015 | test bug | product bug | right | password typo in test data |

All 6 wrong verdicts are product bug vs test bug. The wrong-side flag (tfa/guardrails.py
side_conflict) caught 5 of them, on both sides, with no false alarm; it missed case-0015, where
the relevance check finds no related file (the password-typo blind spot). The root-cause review
check flagged one right verdict (case-0012) and none of the wrong ones.

Conclusion: page dumps change which cases a small model gets wrong, not how many. They are strong
evidence of what happened, and the model sometimes stops there instead of looking for why. Default
stays: dumps are read when a CI run provides them (they fixed two cases); the wrong-side flag is
what catches the mistakes either way. 24 cases, one model, one run per condition (qwen3 is
deterministic at temperature 0: evals/results/determinism-qwen3-week2-vs-week6.md).
