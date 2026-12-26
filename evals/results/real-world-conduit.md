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
| 2 | 2026-12-26 | v0.2.1 | test bug: the login token's localStorage key misspelled in `utils/constants.ts` (`'jwtToken'` -> `'jwt-token'`); every test that calls the API with the saved login fails (8 tests x 3 browsers) with `Could not find "jwt-token" in storage state` | product bug ("the tests consistently fail on rerun, indicating a product bug") | **wrong-side flag: "the only change related to this failure is in test code (`utils/constants.ts`)"** | **wrong, flagged** |
| 3 | 2026-12-27 | v0.2.1 | test bug, two changes in one commit (read from the failures; owner to confirm): an expected URL in `tests/create-article.spec.ts` (`/\/editor$/` -> `/\/editors$/`, 2 tests) and the `slugify()` helper in `utils/test-data.ts` joining words with `_` instead of `-` (1 test); 3 tests x 3 browsers | test bug, "the test is expecting a URL with '/editors' instead of the correct '/editor' path", confidence 95% | none (none needed: verdict and related change agree) | **right category; names one of the two changes** |
| 4 | 2026-12-27 | v0.2.1 | environment (label committed before the run, a8392bb): CI login secrets set to an account that does not exist; empty commit | flaky, "the test timeout is intermittent", confidence 90% | none | **wrong, unflagged; caused by an analyzer bug** |
| 3b | 2026-12-27 | v0.2.2 | the same two test-bug changes as run 3, still in the code; this commit changed only the workflow, so the diff does not contain the cause | test bug, citing both the slug assertion and the `/editors` assertion, confidence 95% | none | **right; both causes now cited** |
| 4b | 2026-12-27 | v0.2.2 | environment, as run 4 (fake CI login secrets); this commit reverts run 3's test changes, an unrelated diff | test bug, "the test is expecting a URL pattern that does not match the actual URL after login", confidence 95% | none | **wrong, unflagged** |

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

Run 2 ([run 51963052810](https://github.com/asifmahbubnaeem/playwright-with-typescript/actions/runs/51963052810)):
a different kind of break from run 1 (test configuration, not a locator), which v0.2.1 was not fixed
for. The model blamed the app again and misread the rerun (failing again rules out flaky, not
test vs app). The flag linked the changed file to the failure through shared words ("jwt",
"token") and caught the contradiction. Caveat: it knew `utils/` holds test code only because the
workflow declares `test-paths: tests/ pages/ fixtures/ utils/`; by default `utils/` would count as
app code and the flag would have stayed silent.

Run 3 ([run 51992652862](https://github.com/asifmahbubnaeem/playwright-with-typescript/actions/runs/51992652862)):
a wrong expected value in a spec, plus a helper bug. Right category, quoting the changed assertion
line; it did not mention the slugify change behind the third failing test, so a person fixing only
what it named would still see one test fail.

Run 4 ([run 51996227675](https://github.com/asifmahbubnaeem/playwright-with-typescript/actions/runs/51996227675)),
break made by Claude at the owner's request, label committed before the run: the login setup step
timed out after the login and all 36 browser tests did not run. The rerun step found no tests to
rerun ("No tests found"), but `get_rerun_result` counted every failed test missing from the rerun's
failures as "passed on rerun", and told the model "0 of 1 failed again; 1 passed". The model called
it flaky. The deterministic rerun rule already ignored incomplete reruns, so no rule fired; only the
tool lacked the check. Fixed in v0.2.2: an incomplete rerun is reported as incomplete, never as
passing (tests/test_playwright_ts.py, EmptyRerunTests). Whether the model then finds "environment"
is untested.

Run 3b ([run 52002580389](https://github.com/asifmahbubnaeem/playwright-with-typescript/actions/runs/52002580389)):
meant as a re-test of run 4, but the login worked (the fake secrets were no longer in effect) and run
3's two changes had not been undone, so it failed exactly as run 3 did. Its diff held only a workflow
change, so the analyzer had to find the cause in the test code, not the diff. It did, and this time
named both the slug assertion and the `/editors` assertion. Not a new kind of break; recorded because
the cause was outside the diff.

Run 4b ([run 52005728211](https://github.com/asifmahbubnaeem/playwright-with-typescript/actions/runs/52005728211)):
run 4 again on v0.2.2, with the workflow now rerunning the whole suite when `--last-failed` finds
nothing. No longer misled into "flaky", but still wrong: it read a login that never reaches the home
page as the test's `waitForURL('**/')` expecting the wrong URL. The diff (a revert of unrelated test
changes) shares no words with the failure, so the wrong-side flag correctly stayed silent, and with
nothing to flag it a test-bug verdict passes unreviewed. What a person would see first (the login page
with an error, nothing in the diff touching login) is not in the evidence: this suite writes no page
dumps and the app is not the repository's.

So far on this project: 4 kinds of break, 6 runs. Verdicts right 2 of 6 (runs 3 and 3b). Wrong
verdicts flagged 1 of 4. No right verdict flagged. 
## Run 4: label written before the run (break made by Claude, at the owner's request)

**Environment.** The CI secrets `USER_EMAIL`, `USER_PASSWORD` and `USER_USERNAME` are set to an
account that does not exist on the Conduit site, so `fixtures/auth.setup.ts` takes its fixed-account
path and its UI login fails. No code changes: the run is triggered by an empty commit, so the diff
is empty. Expected: the setup step fails (waiting for the home page after login), and every browser
test that depends on it fails or is skipped. The analyzer cannot see secrets; the right answer is
only reachable from the evidence (a login that never completes, nothing changed in the code).
