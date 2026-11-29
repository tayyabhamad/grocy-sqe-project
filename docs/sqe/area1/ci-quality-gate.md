# Area 1 — CI quality gate (GitHub Actions)

Owner: Member 1 (23I-0053)

## Pipeline

| Workflow | Trigger | Jobs (all required on `main`) | Owner |
|---|---|---|---|
| `.github/workflows/ci.yml` "CI quality gate" | every pull request to `main`, every push to `main` | `unit-tests` → `sonarqube`; `mutation`; `deploy` (only on push to `main`, `needs` all three) | Member 1 |
| `.github/workflows/e2e.yml` "E2E use-case tests" | same | `e2e-use-cases` (UC-01…UC-06, Playwright + Chromium) | all members |
| `.github/workflows/area2-api.yml` "API tests (Area 2)" | same | `api-tests` (generator `--check`, pytest suite) | Member 2 |
| `.github/workflows/area3-quality.yml` "Area 3 quality" | same | `area3-quality` (usability task tests, access matrix, recovery test). `area3-measurements` (k6, ZAP, Lighthouse/axe, dependency audit) runs only on manual dispatch | Member 3 |
| `.github/workflows/sonar-baseline.yml` | manual | static analysis of the unmodified baseline commit (records the gate, does not enforce it) | Member 1 |

What each gate job does:

* **`unit-tests`:** PHPUnit 13 with Xdebug path coverage. Then `tests/team/unit/check_coverage.py` enforces line and branch coverage for each in-scope method.
* **`mutation`:** Infection 0.35 on the W1/W2 business-rule methods, with `--min-msi` and `--min-covered-msi`.
* **`sonarqube`:**
  * A SonarQube Community Build server starts as a service container. The job imports the Clover coverage and junit results from `unit-tests`.
  * The scanner runs with `sonar.qualitygate.wait=true`, so a failed gate fails the job.
  * The job also runs the per-function complexity side analysis and exports the report artifact.
* **`deploy`:** builds the release package (`git archive` + SHA-256) as an artifact. It runs only when every gate passed, which blocks deployment on any failure.

**No escape hatches.** No step uses `continue-on-error` or `|| true`, and no gate is optional. The only `if: always()` steps upload reports after a failure and cannot turn a red job green. The known-defect tests are not run with `|| true`:

* **Unit tests:** an excluded PHPUnit group.
* **API tests:** `xfail(strict=True)`.
* **Playwright:** `test.fail()`.

So a defect that gets fixed without its marker being removed also turns the build red.

**Branch protection on `main`:**
* All required status checks must pass.
* Applies to administrators too.
* Force-pushes and deletion are not allowed.
* Required checks: `unit-tests (PHPUnit, statement + branch coverage)`, `mutation (Infection, MSI gate)`, `sonarqube (static analysis + quality gate)` and `e2e-use-cases (Playwright)`. `api-tests (pytest)` and `area3-quality` are added once Members 2 and 3 have merged their workflows; a required check that has never reported would block every pull request.

## Thresholds and their justification (single source: `tests/team/ci/thresholds.json`)

| Gate | Threshold | Measured | Why this value |
|---|---|---|---|
| Line coverage per in-scope method (AddProduct, ConsumeProduct, UndoBooking, UndoTransaction, ProductExists, LocationExists) | 100 % | 100 % (label-printer lines of AddProduct excluded, see `coverage.md` §3) | The brief demands 100 %. All lines in scope are reachable and covered, so any uncovered line is a missing test. |
| Branch coverage per in-scope method | 100 % (AddProduct 86 %) | 100 % (AddProduct 86.44 % raw) | AddProduct's 8 missing branches are all label printing (feature off, external printer). Cobertura cannot exclude single branches, so 86 % = 51/59 floored. |
| MSI and covered MSI | 97 % | 97.06 % (Windows), 97.35 % (CI Linux) before the fix; 97.17 % after the fix | Set to the floor of the measured value. Every remaining survivor is analysed as equivalent (`mutation.md`), so a lower score means a new real survivor, which is a weak or missing test. |
| SonarQube `bugs` | > 15 fails | 15 at baseline | 15 bugs are in upstream code we do not change. Any new bug fails. Measured with the same analyser configuration on both sides (`static-analysis.md`, "Measurement consistency"). |
| SonarQube `vulnerabilities` | > 3 fails | 3 | Same reasoning. |
| SonarQube `security_rating` | worse than C fails | C | Must not get worse. |
| SonarQube `sqale_rating` (maintainability) | worse than A fails | A | Must stay A. |
| SonarQube `duplicated_lines_density` | > 14 % fails | 13.6 % | Allows < 0.5 point drift. New copy-paste code would exceed it. |
| SonarQube `coverage` (only `services/StockService.php` is included) | < 60 % fails | 61.1 % (CI) | The whole file includes stock actions outside W1/W2. Our in-scope methods are 100 % covered. A drop below 60 % means tests were removed. |

Why not stricter or looser:

* A threshold below the measured value (for example MSI 90 %) would let a new surviving mutant through unnoticed.
* A threshold above it (for example 100 % MSI) is unreachable because of the equivalent mutants. It would make the gate permanently red and teach the team to ignore it.

## Evidence

| What | Where |
|---|---|
| First green run of the full gate on `main` (unit-tests, mutation, sonarqube, deploy) | [run 46254966341](https://github.com/tayyabhamad/grocy-sqe-project/actions/runs/46254966341) at commit 5af2a62; after the fix merge: [run 46255745215](https://github.com/tayyabhamad/grocy-sqe-project/actions/runs/46255745215) at 4640da8 |
| Blocked pull request: untested 1000-unit consume limit. `unit-tests` failed because the rule regressed 4 BR-03 tare-weight tests, and `mutation` refused to run on a red suite. Merge is blocked by branch protection, which also applies to admins | [PR #1](https://github.com/tayyabhamad/grocy-sqe-project/pull/1), [run 46255317192](https://github.com/tayyabhamad/grocy-sqe-project/actions/runs/46255317192), left open |
| Documented fix (DEF-01 / D-A1-01, issue #3). Commit 58fa7e7 (regression test UT-BR04-25) was **red**; commit 186e453 (fix plus MC/DC tests) was **green**; merged as 4640da8 | [PR #2](https://github.com/tayyabhamad/grocy-sqe-project/pull/2): red [run 46255357440](https://github.com/tayyabhamad/grocy-sqe-project/actions/runs/46255357440), green [run 46255454680](https://github.com/tayyabhamad/grocy-sqe-project/actions/runs/46255454680) and E2E [run 46255454682](https://github.com/tayyabhamad/grocy-sqe-project/actions/runs/46255454682) |
