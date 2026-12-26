# Real-world runs: a Playwright + TypeScript project the analyzer was not built on

Project: [playwright-with-typescript](https://github.com/asifmahbubnaeem/playwright-with-typescript),
an end-to-end suite (5 specs, page objects, an API client) against the public Conduit demo site, run
in 3 browsers on GitHub Actions. The site is not the project owner's, so its failures can be test
bugs, flaky tests or environment problems, not product bugs in code the repo contains.
Each break is made by the project owner, labelled in writing before the push, and pushed with a
neutral commit message; the analyzer sees only what the CI run produces.

| # | Date | Analyzer | Label (owner) | Verdict | Review flag | Result |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 2026-12-26 | v0.2.0 | test bug: a page-object locator typo, `getByRole('button')` -> `getByRole('buton')` in `pages/ArticlePage.ts`; the delete-article test fails in all 3 browsers | product bug, "the delete button is not properly rendered", confidence 95% | none | **wrong, unflagged** |

Run 1 ([run 51836489471](https://github.com/asifmahbubnaeem/playwright-with-typescript/actions/runs/51836489471)), three causes:
1. `get_test_source` turned the Playwright id `delete-article.spec.ts::Delete Article › ...` into the
   Python path `delete-article/spec/ts.py`, so the model never saw the test's code; its first
   piece of "evidence" is that error.
2. The wrong-side flag did link the changed file to the failure (shared words "delete", "article"),
   but read `pages/ArticlePage.ts` as app code: page-object folders were not known as test code, and
   in a repository that holds only tests, nothing tells it so. A product-bug verdict therefore
   looked consistent.
3. The model ignored the typo in the call log (`waiting for getByRole('buton', ...)`), which also
   went unparsed: the awaited-element parser knew only `locator(...)`.

Fixed in v0.2.1, after seeing this case (so run 1 is in-sample for the fixes): Playwright/JS test ids
and `test("title")` blocks; `getBy...(...)` awaited elements; page-object, fixture and support folders
counted as test code; a `test-paths` input to declare test code. Replayed on run 1's shape
(tests/test_playwright_ts.py), the flag now fires. The lab's results are unchanged. The next run, a
different break the analyzer has not been fixed for, is the real test.
