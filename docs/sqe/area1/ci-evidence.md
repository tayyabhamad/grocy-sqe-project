# CI evidence: screenshots of the GitHub pages

These screenshots were captured automatically (GitHub pages) or by the E2E tests themselves (Grocy pages) with Playwright (headless Chromium, not logged in) from the public GitHub pages of the repository, and are unedited. The live pages are linked in each caption. Branch protection settings are not visible to visitors, so they are saved as the raw GitHub API response in [`branch-protection-main.json`](../evidence/ci/branch-protection-main.json): four required checks, `enforce_admins: true`, force-push off.

## Blocked pull request: PR #1

The untested rule fails `unit-tests` and `mutation`; `sonarqube` and `deploy` never run, and merge is blocked.
([PR #1](https://github.com/tayyabhamad/grocy-sqe-project/pull/1), [run 46255317192](https://github.com/tayyabhamad/grocy-sqe-project/actions/runs/46255317192))

![Run of the blocked PR](../evidence/ci/screenshots/run-46255317192-blocked-pr.png)

## Documented fix: PR #2, red before the fix

Commit 58fa7e7 adds the regression test UT-BR04-25 only, and the gate fails.
([run 46255357440](https://github.com/tayyabhamad/grocy-sqe-project/actions/runs/46255357440))

![Red run before the fix](../evidence/ci/screenshots/run-46255357440-red-before-fix.png)

## Documented fix: PR #2, green after the fix

Commit 186e453 contains the fix and the MC/DC tests, and every gate passes.
([run 46255454680](https://github.com/tayyabhamad/grocy-sqe-project/actions/runs/46255454680))

![Green run after the fix](../evidence/ci/screenshots/run-46255454680-green-after-fix.png)

## Main after the merge: the deploy job runs only when every gate passed

([run 46255745215](https://github.com/tayyabhamad/grocy-sqe-project/actions/runs/46255745215))

![Main after merge with deploy](../evidence/ci/screenshots/run-46255745215-main-after-merge-deploy.png)

## Defects as GitHub Issues

The open defect issues carry severity, priority, status, category, triage and area labels.
([issues](https://github.com/tayyabhamad/grocy-sqe-project/issues?q=is%3Aissue+label%3Adefect))

![Open defect issues](../evidence/ci/screenshots/issues-open.png)

DEF-01 went through its lifecycle to *closed (verified)*, with the red and green runs recorded.
([issue #3](https://github.com/tayyabhamad/grocy-sqe-project/issues/3))

![Issue 3 closed](../evidence/ci/screenshots/issue-3-def01-closed.png)

## Examples of test-generated screenshots

#### UC-02-EXC3: before the fix (original E2E run, defect DEF-01 / D-UC-01)

![UC-02-EXC3 before the fix](../evidence/e2e/screenshots/UC-02-EXC3_D-UC-01_undo-after-consume.png)

*Above, before the fix:* the undo of a partly consumed purchase was **accepted**. The 10-piece purchase is struck through as "Undone", while its −4 consume booking is still active, so stock and journal disagree.

#### UC-02-EXC3: after the fix (same test re-run on `main` after PR #2)

![UC-02-EXC3 after the fix](../evidence/e2e/screenshots/UC-02-EXC3_after-fix_undo-refused.png)

*Above, after the fix:* the undo is **refused** with "Booking has subsequent dependent bookings, undo not possible", and the purchase stays active.

#### UC-04-EXC2: defect D-UC-04 (consume from a specific stock entry)

![UC-04-EXC2](../evidence/e2e/screenshots/UC-04-EXC2_D-UC-04_specific-entry-over-consume.png)

*Above:* the page reports "Removed 3 Pieces" although only 2 were booked from the chosen entry.
