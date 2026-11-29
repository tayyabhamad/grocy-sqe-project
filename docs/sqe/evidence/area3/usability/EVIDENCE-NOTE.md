# Note on the Playwright evidence folders

* `playwright-run1/` is the original run reported in `docs/sqe/area3/usability.md`. Its `test-results/` subfolder (Playwright's per-test output) was **accidentally deleted** on 2026-11-29 while the files were being packaged for hand-over: the copy script treated `test-results` as a cache folder. Everything else in the folder is the unedited original.
* `playwright/` is a **complete re-run** of the same 8 tests on the same build (with the `/consume` fix applied), made the same day to replace the lost raw output. Result: 8 tests behaved as expected (4 passed, 4 expected-fail known defects), identical to run 1. Console output: `playwright/run.log`.
