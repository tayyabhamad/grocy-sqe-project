# SQE-TP-01 — Test plan: Grocy 4.7.1 stock module (W1 Purchase / W2 Consume)

| Item | Value |
|---|---|
| Plan identifier | SQE-TP-01 |
| Version | 1.1 — 2026-11-29, after execution (see [§16 Change log](#16-change-log)). The body is the v1.0 plan; v1.1 records what changed during execution |
| Structure | IEEE 829 test plan, condensed |
| System under test | Grocy 4.7.1, baseline commit `146f73af47fe65f806b6eea0ac5f3bee7cb62cb5`, stock module |
| Test basis | [`../00-test-basis.md`](../00-test-basis.md): W1/W2, FR-01…FR-11, BR-01…BR-04, roles, A-01…A-03 |
| Set-up | [`../01-setup.md`](../01-setup.md) |
| Companion documents | [risk-register.md](risk-register.md) · [estimation.md](estimation.md) · [exit-criteria.md](exit-criteria.md) · [gqm.md](gqm.md) · [defect-management.md](defect-management.md) · [progress-report-template.md](progress-report-template.md) · [traceability.md](traceability.md) · [progress-report.md](progress-report.md) · [completion-report.md](completion-report.md) |
| Prepared by | Test management (shared): 23I-0053, 24P-3039, 24I-3061 |

## 1. Introduction and objectives

The project tests the purchase (W1) and consume (W2) workflows of Grocy's stock module, plus undo,
which belongs to both. The two workflows share one record: the product's `stock` rows and
`stock_log` bookings. Grocy has no upstream test suite, so every test is ours, under `tests/team/`.

| ID | Objective |
|---|---|
| O-1 | Show whether W1, W2 and undo meet FR-01…FR-11 and BR-01…BR-04 on the shared record |
| O-2 | Spend test effort in proportion to product risk, starting with the Very-high risk PR-04 (undo consistency, A-02) |
| O-3 | Measure quality with the GQM metrics ([gqm.md](gqm.md)) and evaluate the release criteria ([exit-criteria.md](exit-criteria.md)) |
| O-4 | Evaluate security (access control, information disclosure, dependencies), performance and recovery, usability and accessibility, and compatibility (ENV-01) |
| O-5 | Leave every member able to explain every area in the viva |

## 2. Test items

| Item | Version / location |
|---|---|
| Stock service (business rules) | `services/StockService.php`: `AddProduct` L112, `ConsumeProduct` L365, `UndoBooking` L1485, `UndoTransaction` L1670 |
| Stock REST API | `controllers/Api/StockApiController.php`; routes in `routes.php` L196–226 |
| Stock pages | `controllers/StockController.php`; `views/purchase.blade.php`, `views/consume.blade.php`, `views/stockjournal.blade.php`; `public/viewjs/purchase.js`, `consume.js`, `stockjournal.js` |
| Error handling (A-03) | `app.php` L121, `controllers/ExceptionController.php` |
| Permissions | `controllers/Users/User.php` (`CheckPermission`), `permission_hierarchy` table |
| API specification | `grocy.openapi.json` (upstream); in-scope subset maintained by Area 2 under `tests/team/api/openapi/` |
| Dependencies | `composer.lock` (→ `packages/`), `yarn.lock` (→ `public/packages/`) |

**Business-rule code (BRC).** The white-box target of EC-1 and EC-2. Line numbers are at the baseline:

| Method | Lines | Rules |
|---|---|---|
| `StockService::AddProduct` | L114–180 | BR-01 (L120), BR-03 (L128–143), BR-02 (L145–180) |
| `StockService::ConsumeProduct` | L367–421 | BR-01 (L372, L412–421), location check (L377), BR-03 (L384–399) |
| `StockService::UndoBooking` | L1487–1546 | BR-04 (state and dependency checks L1487–1509; reversal of purchase/consume L1511–1546) |

## 3. Scope

### 3.1 Features to be tested

| Feature | Requirements | Levels |
|---|---|---|
| Purchase (W1), incl. default due date and tare weight | FR-01, FR-02, FR-03, FR-04, BR-01, BR-02, BR-03 | unit, API, E2E (UC-01, UC-05) |
| Consume (W2), incl. FIFO, location/entry, spoiled, tare weight | FR-05, FR-06, FR-07, FR-08, BR-01, BR-03 | unit, API, E2E (UC-03, UC-04, UC-05) |
| Undo of a booking or a transaction | FR-09, BR-04 | unit, API, E2E (UC-02) |
| Permissions for purchase/consume/undo | FR-10 | API, E2E (UC-06), security |
| Reading the shared record | FR-11 | API (used as oracle), E2E |
| Non-functional | security, performance efficiency, recoverability, usability, accessibility, compatibility | see §5 |

Use cases. Each one is automated in Playwright by its owner:

| UC | Title | Owner | Flows (main / alternative / exception) | Requirements | Risks |
|---|---|---|---|---|---|
| UC-01 | Receive purchased stock | M1 23I-0053 | purchase with due date, price and location / no due date ⇒ default / inactive product, amount ≤ 0, double submit | FR-01, FR-02, FR-03, BR-01, BR-02 | PR-01, PR-02, PR-08 |
| UC-02 | Undo a stock booking | M1 23I-0053 | undo a purchase or consume in `/stockjournal` / undo a whole transaction / already undone, dependent booking, partly consumed purchase (A-02) | FR-09, BR-04 | PR-04 |
| UC-03 | Consume stock | M2 24P-3039 | consume FIFO / consume all / amount > stock rejected, stock unchanged | FR-05, FR-06, BR-01 | PR-01, PR-05 |
| UC-04 | Consume with location/entry/spoiled options | M2 24P-3039 | consume at a location / a specific entry / spoiled; amount > entry | FR-07, FR-08 | PR-05, PR-13, PR-15 |
| UC-05 | Tare-weight weigh-in purchase/consume | M3 24I-3061 | purchase by gross weight / consume by gross weight / gross ≤ tare + stock rejected | FR-04, BR-03 | PR-03 |
| UC-06 | Role-restricted stock handling | M3 24I-3061 | manager purchase/consume/undo / clerk purchase only / clerk consume or undo denied, stock unchanged | FR-10 | PR-06, PR-07 |

### 3.2 Features not to be tested

* Out of scope per the test basis §7: recipes, shopping lists, chores, batteries, tasks, equipment,
  calendar, barcode lookup plugins, LDAP/reverse-proxy auth, and the inventory, transfer and open
  stock actions, except where W1/W2 call them.
* Production deployment (nginx/Apache, PHP-FPM with several workers). For this reason the
  concurrent-consume race (PR-11) cannot be reproduced and is reported as residual risk.
* Active security testing and penetration tests. ZAP runs **passively** only, and only against `127.0.0.1`.
* Load beyond 5 virtual users, soak tests and capacity planning.
* Cross-browser and mobile layouts: only the browser projects in the Playwright configs are used, and no cross-browser claim is made.
* Locales other than the default (`en`).
* Fixing upstream Grocy beyond the minimal fixes chosen at triage ([defect-management.md](defect-management.md) §3).

## 4. Approach

### 4.1 Risk-based principle

The test depth comes from the [risk register](risk-register.md) (score = likelihood × impact).
The level sets the **depth**; the quality characteristic sets the **technique family**. Work in
each session follows score order, so PR-04 comes first, then PR-03/PR-05, PR-07, and so on. When a
risk is re-scored at a control point (§9), its depth changes from the next session onward.

### 4.2 Depth by risk level

| Level (score) | Depth | Functional techniques | Non-functional techniques | Regression | Review |
|---|---|---|---|---|---|
| **Very high (20–25)** | Exhaustive within the rule | State transition (all states, every valid and invalid transition, 1-switch sequences); MC/DC on every decision; 100 % branch; mutation with no surviving non-equivalent mutant on the rule's lines; 3-value BVA; API negative tests; E2E use case incl. exception flows; reconciliation invariant after every step | — | Every CI run and the final run | Test design peer-reviewed by a second member |
| **High (10–16)** | Thorough | MC/DC (MCC where ≤ 3 conditions); 100 % branch; mutation (EC-2 target); 3-value BVA; decision table; state transition where state exists; API negatives (each invalid class, auth); ≥ 1 E2E flow | Dedicated scenario with a numeric threshold plus negative probes (full access matrix, failure injection, error-body assertions) | CI where automatable, plus the final run | Owner, with a peer spot-check |
| **Medium (5–9)** | Focused | EP (valid + each invalid class) + 2-value BVA; decision table if ≥ 2 conditions; API happy path + key negatives | Tool-based scan with a pass/fail threshold (axe-core, k6, `composer`/`yarn audit`, ZAP passive) plus one manual check (e.g. keyboard walkthrough) | Final run | Owner |
| **Low (1–4)** | Smoke | One positive test, or used as an oracle by other tests; 10-minute exploratory charter | Single scan or checklist | Final run | — |

The risk-by-risk allocation of techniques, owners and evidence is in [risk-register.md §4](risk-register.md#4-register--response-technique-and-depth-decided-by-the-level).

### 4.3 Test oracles

1. Expected outcomes from the test basis (§1 worked example, FR/BR tables), from `grocy.openapi.json`
   and from the in-app help texts.
2. The assumptions A-01…A-03, where the documentation is silent.
3. The **reconciliation invariant** for W1/W2/undo sequences ([risk-register.md §4](risk-register.md)).
   For each product, the sum of `stock.amount` must equal the sum of the active (`undone = 0`)
   purchase, consume and inventory-correction booking amounts.
4. **Side-effect oracle for rejections.** A rejected or denied request must leave `stock_amount`
   unchanged (read with the manager key) and must not write a booking.
5. Non-functional thresholds from [exit-criteria.md](exit-criteria.md).

The code is used to *find* paths and decisions, never as the expected result. This keeps
white-box tests from simply confirming what the code already does.

### 4.4 Code-review input

Before any test ran, reading the BRC and the API controller produced nine observations
(CR-01…CR-09, [risk-register.md §2](risk-register.md#2-evidence-from-code-reading-plan-time)).
Each one is a test target with an owner. None counts as a defect until a test confirms it.

### 4.5 Traceability and result format

* Every automated test names at least one of FR-xx, BR-xx, UC-xx or PR-xx in its name, marker,
  group or tag (PHPUnit `#[Group]`, pytest marker, Playwright title tag).
  [gqm.md](gqm.md) computes requirements coverage from these tags.
* Every suite also writes JUnit XML in the measured run (PHPUnit `--log-junit`, pytest `--junitxml`,
  Playwright `junit` reporter), so pass rates can be aggregated the same way for all suites.
* Measured runs use **retries = 0**. A test that passes only on a retry is reported as flaky.

### 4.6 Regression and CI

* Area 1's CI quality gate (GitHub Actions) runs the white-box suite with coverage and the
  SonarQube quality gate on every push and pull request. `sonar-baseline.yml` (manual dispatch)
  analyses the unmodified baseline for comparison.
* The API, E2E and non-functional suites run locally on Windows against freshly reset
  instances. The final run (S5/F2) re-runs everything on the submission commit.
* A defect fix is verified on a reset instance, and the regression test that exposed the defect
  stays in its suite.

## 5. Test levels, tools and owners

| Level | Test object | Main techniques | Tools (version) | Owner | Instance / place |
|---|---|---|---|---|---|
| Static | In-scope PHP/JS files; manual review of the BRC | Static analysis, quality gate, review checklist | SonarQube Community (`sonarqube:community`), `sonarsource/sonar-scanner-cli` | M1 23I-0053 | CI (`ubuntu-24.04`) |
| Unit / white-box | `AddProduct`, `ConsumeProduct`, `UndoBooking` (BRC) | Statement and branch coverage, MCC/MC-DC, BVA, state transition, mutation (+ 2 custom mutators) | PHPUnit ^13.4, Xdebug 3.5.3, Infection ^0.35.13 | M1 23I-0053 | In-process, isolated SQLite fixture; CI |
| API / integration | 10 endpoints: add, consume, by-barcode add/consume, undo booking, undo transaction, GET product, product entries, booking, transaction; W1→W2 through the shared record | EP, BVA, decision table, state transition (booking states), auth and negative tests, integration sequences, idempotency probe (A-01), error-body checks (A-03) | Python 3.12.10, pytest, requests; OpenAPI subset + EP/BVA generator | M2 24P-3039 | `api` :18081 |
| System / browser E2E | UC-01…UC-06 | Use-case testing (main, alternative and exception flows) | Playwright ^1.65.1 | UC owners (M1, M2, M3) | `e2e` :18082 |
| NF: usability and accessibility | `/purchase`, `/consume`, `/stockjournal` | Task-based usability scenarios, WCAG 2.1 A/AA automated checks, keyboard walkthrough, fix-and-retest | Playwright, @axe-core/playwright ^4.14.1, Lighthouse ^13.6.0 | M3 24I-3061 | `ux` :18083 |
| NF: security (defensive) | Permission enforcement, error responses, dependencies | Access-control matrix, passive scan, dependency audit | Playwright, OWASP ZAP 2.17.0 (passive proxy), `composer audit`, `yarn audit` | M3 24I-3061 | `sec` :18084 (through ZAP) |
| NF: performance and recovery | W1/W2 API under load; restart after failure | Load test with thresholds; failure injection + recovery check | k6 2.4.0, `grocyctl.py` | M3 24I-3061 | `perf` :18085 |

## 6. Roles and responsibilities

| Role | Who | Responsibilities | Backup for the viva |
|---|---|---|---|
| Area 1 owner | Member 1, 23I-0053 | SonarQube, white-box unit tests, MCC/MC-DC tables, Xdebug branch coverage, Infection with 2 custom mutators, CI quality gate; UC-01, UC-02. Risk lead for PR-01/02/03/04 (unit) and PR-14 (CI) | M2 |
| Area 2 owner | Member 2, 24P-3039 | OpenAPI subset, EP/BVA test-data generator, pytest API and integration tests; UC-03, UC-04. Risk lead for PR-05, PR-07 (API), PR-08, PR-13, PR-15 | M3 |
| Area 3 owner | Member 3, 24I-3061 | UC-05, UC-06; usability/accessibility (Playwright, Lighthouse, axe-core); security (access matrix, ZAP passive, audits); performance and recovery (k6, failure-and-recovery test). Risk lead for PR-06, PR-09, PR-10, PR-11, PR-12 | M1 |
| Test management | Shared by all three; consolidation by the coordinator: **the AI coding agent (Claude Code) working for Member 1, 23I-0053** ([ai-use-record.md](../ai-use-record.md)) | This folder. Each member keeps the rows for their own area (risks, estimates, defects); the coordinator writes the progress and completion reports and keeps the change logs | — |
| Defect triage | Owner of the area where the defect was found, plus a second member for S1/S2 (four-eyes rule) | Severity, priority, category and decision ([defect-management.md](defect-management.md)) | — |

## 7. Environment

| Component | Local (execution) | CI |
|---|---|---|
| OS | Windows 11 Pro (10.0.26300) | GitHub-hosted `ubuntu-24.04` |
| PHP | 8.5.13 NTS x64 | 8.5 via `shivammathur/setup-php` |
| SQLite linked into PHP | **3.53.4** (DLL swapped). The bundled 3.54.1 breaks migration 0210 and product inserts (**ENV-01**) | Runner's distro SQLite; `ci.yml` prints `sqlite_version()` in every run log. The value was not copied into the repository, so it is not recorded here |
| Web server | PHP built-in server `php -S 127.0.0.1:<port> -t public`, single process, one instance per suite (ports 18080–18085) | Same, on 127.0.0.1 |
| Data | `GROCY_DATAPATH=instances/<name>`; `golden.db` snapshot per instance | Fresh instance per job |
| Build / runtimes | Composer 2.11.3; Node.js 24.19.0 / npm 11.17.0; yarn 1.22.22 (npx); Python 3.12.10; OpenJDK 21 | as installed by the workflow |
| Test tools | Xdebug 3.5.3, PHPUnit ^13.4, Infection ^0.35.13, Playwright ^1.65.1, @axe-core/playwright ^4.14.1, Lighthouse ^13.6.0, k6 2.4.0, OWASP ZAP 2.17.0 | PHPUnit/Xdebug/Infection; SonarQube Community as a service container, with `SONAR_ES_BOOTSTRAP_CHECKS_DISABLE=true` and the scanner in Docker |

Environment rules:
* Each run report records the PHP, SQLite and tool versions, because PR-14 means a pass in one
  environment is not evidence for the other.
* All scripts quote paths. The local repository path contains spaces (`…\Semester 6\…`, PJ-03).
* Load figures describe the single-process built-in server on one laptop. They are not capacity
  figures for a production deployment.

## 8. Test data

| Aspect | Rule |
|---|---|
| Seed | `tests/team/scripts/seed_data.json` holds synthetic data only: users `admin`/`manager`/`clerk` with throw-away passwords and fixed test API keys; QUs Piece (2), Pack (3), Gram (4); locations Fridge (2), Warehouse (3), Pantry (4), Freezer (5, `is_freezer=1`); products 1–6 (keyboard stock 0, mouse stock 5, milk 7 d / 30 d after freezing, ice cream −1 after freezing, flour jar tare 200 g with net 1000 g, discontinued product inactive) |
| Create | `python -I tests/team/scripts/grocyctl.py up <name> <port>` migrates, seeds and snapshots `golden.db` and `golden_seed_info.json` |
| Reset | `grocyctl.py reset <name>` deletes the DB and its `-wal`/`-shm`/`-journal` files, then copies `golden.db` back. Reset **before every suite run**. Never reset while a suite is running against that instance. One suite per instance (port plan in `01-setup.md`) |
| Isolation inside a suite | Tests that accumulate state either reset or work on stock they create themselves (purchase, then consume within the test). Expected values are always read back from the API, never assumed |
| Generated data (Area 2) | The EP/BVA generator derives valid classes, invalid classes and boundaries per parameter from the OpenAPI subset (`amount`, `best_before_date`, `price`, `location_id`, `stock_entry_id`, `spoiled`, `exact_amount`, product id). Output goes to `tests/team/api/generated/` and is versioned with the tests |
| Key boundary values | amount −0.01 / 0 / 0.01; consume SQE Mouse (stock 5) 4.99 / 5 / 5.01; tare SQE Flour Jar purchase gross 1199.99 / 1200 / 1200.01 and consume gross 199.99 / 200 / 200.01 / 1200.01; `default_best_before_days` −1 / 0 / 1; after freezing −2 / −1 / 0; product 1 (active) / 6 (inactive) / 999 (missing); location 2…5 / 999 / `"abc"` |
| Time | BR-02 expected dates are computed at run time from the test machine's date. BR-02 suites do not run between 23:50 and 00:10 (PJ-05) |
| Privacy | No personal data. The credentials only work on local instances and are documented as test values |

## 9. Schedule

The work runs on **2026-11-29 in one intensive working day with a 5–6 h window**. This plan is in
hours and sessions, not weeks. Times are relative to the start of the window (T0 = 00:00); the
actual start time was **13:45** (T0). On the day, the AI agent finished the working-day work at T0 + 2:25 (16:10), so the planned control points were replaced by checkpoints CP-1 14:45, CP-2 15:45 and CP-3 16:10 (v1.1, [progress-report.md §0](progress-report.md#0-why-checkpoints-and-not-weeks)). The estimate behind this schedule is in [estimation.md](estimation.md).

### 9.1 Working day

| Session | Time | Duration | Work (by track) | Output / control point |
|---|---|---|---|---|
| S0 | 00:00–00:30 | 0:30 | All: kick-off, test basis (W1/W2, FR/BR, roles, A-01…A-03), area ownership, risk identification | `00-test-basis.md`, draft risk list |
| S1 | 00:30–01:30 | 1:00 | M1 + coordinator: toolchain, ENV-01 diagnosis and SQLite 3.53.4 swap, `grocyctl.py` instances, seed, golden DB. M2/M3: their own tool installs (Python env, Playwright browsers, k6, ZAP) | `01-setup.md`. **CP1 (01:30): entry criteria EN-1…EN-5** |
| S2 | 01:30–03:30 | 2:00 | **A1:** Sonar baseline, CFG + MC/DC tables, PHPUnit for the BRC with branch coverage, Infection config; UC-01/02. **A2:** OpenAPI subset, generator, API and integration tests (the A-02 sequence first); UC-03/04. **A3:** UC-05/06, axe/Lighthouse, access matrix, ZAP set-up, k6 and recovery scripts. **TM:** this folder | **CP2 (03:30): mid-point; apply the de-scope order if > 30 min behind** |
| S3 | 03:30–04:30 | 1:00 | All: execution run 1 on freshly reset instances; Infection run; k6; ZAP passive; audits; defects logged and triaged | **CP3 (04:30): progress report #1; risk re-score** |
| S4 | 04:30–05:15 | 0:45 | Fix P1 defects (test or product). Accessibility fix on the chosen screen, then retest. Surviving mutants lead to new tests or custom mutators. Make the CI gate green. Regression run of the affected suites | Defects verified |
| S5 | 05:15–06:00 | 0:45 | **CP4 (05:15): go/no-go for the final run.** Final run; fill the actuals in exit-criteria, GQM and estimation; RCA/CAPA and Pareto; completion report draft; change logs | Progress report #2 (end of day) |

**5-hour variant.** S2 ends at 03:00 (−30 min), S4 lasts 0:30 (−15 min) and S5 lasts 0:30 (−15 min).
The de-scope order (§9.3) absorbs the lost hour.

```mermaid
gantt
    title Working day 2026-11-29 (relative time, T0 = 00:00)
    dateFormat HH:mm
    axisFormat %H:%M
    section Shared
    S0 Kick-off, test basis, risks         :s0, 00:00, 30m
    S1 Environment, ENV-01, seed and reset :s1, after s0, 60m
    CP1 entry criteria                     :milestone, cp1, 01:30, 0m
    section Area 1 (M1)
    Static, white-box, UC-01 and UC-02     :a1, after s1, 120m
    section Area 2 (M2)
    OpenAPI, generator, API, UC-03 and UC-04 :a2, after s1, 120m
    section Area 3 (M3)
    UC-05 and UC-06, a11y, security, k6    :a3, after s1, 120m
    section Test management
    Plan, risks, estimate, exit, GQM       :tm, after s1, 120m
    section All
    CP2 mid-point                          :milestone, cp2, 03:30, 0m
    S3 Execution run 1 and triage          :s3, 03:30, 60m
    CP3 progress report 1                  :milestone, cp3, 04:30, 0m
    S4 Fix, retest, mutants, CI green      :s4, 04:30, 45m
    CP4 go or no-go                        :milestone, cp4, 05:15, 0m
    S5 Final run, metrics, report draft    :s5, 05:15, 45m
```

### 9.2 Follow-up after the working day

| Step | When | Who | Work | Done when |
|---|---|---|---|---|
| F1 | Before submission (date not fixed at the time of writing) | Each member (≈ 0.5–1.5 h each) | Commit checklist below | Every area has commits from its owner's account |
| F2 | After F1 | Coordinator | Final run on the submission commit (CI + local). Replace every remaining placeholder in exit-criteria, GQM, estimation (actuals) and risk register (residual risk). Finish the completion report. Add a change-log entry | No placeholder left except values that cannot be known, each with a reason (done for the CP-3 values in v1.1; repeat for any value the final run changes) |
| F3 | Before the viva (date not fixed at the time of writing) | All (≈ 1 h each + a joint walkthrough) | Each owner walks through their area. The backup (§6) explains it back. Rehearse the demo script: worked example W1→W2→rejection, the A-02 undo sequence, the access matrix, the k6 summary, the mutation report | Each member answers the question bank for the other two areas |

**Commit checklist (F1)**, one per member:
1. Update the local clone. Set up per `01-setup.md`. On Windows, check that `sqlite_version()` reports 3.53.4 (ENV-01).
2. `grocyctl.py up <instance> <port>`, then `reset`.
3. Run your own suites. Compare with the reported results and send any difference to the coordinator.
4. Review that each test carries its FR/BR/UC/PR tag and that only the synthetic seed credentials appear.
5. Commit your area from your own account, with messages naming the area and the issue numbers.

### 9.3 De-scope order (time-box contingency)

At a control point more than 30 minutes behind, apply the next step. Steps are taken in order.

| Step | Cut | Risk affected (level) |
|---|---|---|
| 1 | Lighthouse runs beyond the one fixed screen (axe stays) | PR-10 (M) |
| 2 | Additional k6 scenarios; steady state cut from 3 min to 1 min | PR-11 (M) |
| 3 | PR-13 invalid-class corpus cut to the CR-02/CR-09 classes | PR-13 (M) |
| 4 | Sonar triage limited to blocker/critical issues and security hotspots in in-scope files | PR-12/PR-13 (M) |
| 5 | Mutation outside the BRC methods | — |
| 6 | 1-switch sequences beyond the three listed for PR-04 | PR-04 (VH), last resort |

**Never cut:** PR-04 tests (unit, API, UC-02); the PR-01 boundaries; the measurement of EC-1…EC-5;
defect logging; both custom mutators and the six use cases (required by the brief).

## 10. Entry criteria

| ID | Criterion | Check |
|---|---|---|
| EN-1 | Test basis baselined (FR/BR, roles, A-01…A-03) and risk register v1.0 agreed | `00-test-basis.md`, this folder |
| EN-2 | The instance migrates without error on the target environment and the seed is loaded; ENV-01 workaround active on Windows | `grocyctl.py up`; `sqlite_version()` recorded |
| EN-3 | Smoke: the worked example passes on `dev` (purchase 10 → consume 4 → consume 7 rejected → stock 6) | API calls with the manager key |
| EN-4 | The golden snapshot exists for the suite's instance, and reset restores it (keyboard stock 0, mouse stock 5) | `grocyctl.py reset`, `info` |
| EN-5 | Tools at the versions in §7. Level-specific checks: unit needs Xdebug loaded in coverage mode; load tests need a green functional smoke on `perf` (a broken build is not load-tested); security needs ZAP in passive mode with scope restricted to `127.0.0.1:18084` | `php -v`, tool `--version` |

## 11. Exit criteria

| ID | Criterion |
|---|---|
| EX-1 | 100 % of the planned tests for Very-high and High risks executed. Medium risks: their scans executed. Low risks: smoke executed |
| EX-2 | Release criteria EC-1…EC-5 evaluated with actual values ([exit-criteria.md](exit-criteria.md)), each marked met or not met with a justification |
| EX-3 | No open S1 defect. Every open S2 has a recorded triage decision, a workaround and a residual-risk entry |
| EX-4 | Requirements coverage measured (EC-7). Every FR/BR has at least one executed test, and any failing test is linked to a defect |
| EX-5 | Completion report written; residual-risk column of the register filled; this plan's change log updated |

**Item pass/fail.** A test passes when the actual result matches its oracle (§4.3), including the
side effects: stock and bookings unchanged on rejection, the invariant held. A test that cannot run
because of the environment is **blocked**, not failed, and it is reported.

## 12. Suspension and resumption

| Suspend when | Scope suspended | Resume when |
|---|---|---|
| Migration or seed fails on an instance (e.g. ENV-01 recurs), or reset does not restore the snapshot | All suites on that instance | Cause fixed; instance recreated with `up`; EN-2…EN-4 re-checked |
| An S1 defect blocks W1 or W2 (purchase or consume impossible) | E2E, performance and recovery runs that need the workflow | Fix verified, or a workaround agreed and documented |
| More than 20 % of a suite fails in one run with mixed, unrelated causes (unstable build or environment) | That suite | Smoke green after reset; the suite re-runs **from the start**, not from the failure point |
| Shared-state contamination detected (two suites on one instance, results that depend on test order) | Affected suites | Isolation restored (port plan, reset); suites re-run |
| SonarQube container or quality gate unavailable in CI | Quality-gate evaluation only (unit tests continue) | Container healthy, or the manual baseline workflow gives the evidence |
| A security tool sends traffic outside `127.0.0.1`, or is in active-scan mode | All security testing, immediately | Configuration corrected and reviewed by a second member |
| CP4 reached with exit criteria not measurable in time | New test design (only execution and reporting continue) | Follow-up F2 |

Every suspension and resumption is recorded in the next progress report with its time, cause and
the action taken.

## 13. Deliverables

| Deliverable | Location | Owner |
|---|---|---|
| Test basis; set-up | `docs/sqe/00-test-basis.md`, `docs/sqe/01-setup.md` | Shared |
| Test management documents | `docs/sqe/test-management/` ([README](README.md)) | Shared |
| Instance control and seed | `tests/team/scripts/` | Shared (M1) |
| White-box and mutation suites; CI | `tests/team/unit/`, `tests/team/mutation/`, `tests/team/ci/`, `.github/workflows/` | M1 |
| API suite, OpenAPI subset, generator, generated data | `tests/team/api/` (`openapi/`, `generator/`, `generated/`) | M2 |
| E2E use cases | `tests/team/e2e/` | UC owners |
| Usability/accessibility, security, performance suites | `tests/team/usability/`, `tests/team/security/`, `tests/team/performance/` | M3 |
| Run reports (JUnit XML, coverage, Infection, axe, Lighthouse, ZAP, k6, audits) | `docs/sqe/evidence/` (`area1/`, `area2/`, `area3/`, `e2e/`); CI artifacts per GitHub Actions run | Suite owners |
| Defect log | GitHub Issues with the labels in [defect-management.md](defect-management.md) | All |
| Progress reports #1, #2, #3 | [progress-report.md](progress-report.md) (#1, checkpoints CP-1…CP-3). #2 at F2, if values change, from [the template](progress-report-template.md) | Coordinator |
| Test completion report, slides | [completion-report.md](completion-report.md). Slides: not produced yet (follow-up) | Coordinator + all |

## 14. Risks and contingencies

All product and project risks, with their technique, owner and status, are in the
[risk register](risk-register.md). The contingencies that shape this plan:

| Risk | Contingency in this plan |
|---|---|
| PJ-01 time box (H 16) | Risk-ordered sessions, four control points, the de-scope order (§9.3), reporting and viva prep in the follow-up |
| PJ-02 teammates' commits (H 16) | Commit checklist and F1 (§9.2); honest attribution in the completion report |
| PJ-03 tool/CI instability (H 12) | Pinned versions (§7), suspension rules (§12), fallback evidence from the manual Sonar workflow |
| PJ-04 viva knowledge transfer (H 12) | Backups (§6), F3 walkthrough, each member runs the other areas' suites once |
| PJ-05 invalid results (M 9) | Data rules (§8), retries = 0, suite isolation |
| PR-04 undo consistency (VH 25) | Investigated first in S2, because the outcome decides EC-1 and the fix-or-defer triage |
| PR-14 ENV-01 (H 12) | SQLite version pinned and recorded per run; CAPA-01 |

## 15. Approvals

| Member | Role | Approved v1.0 |
|---|---|---|
| 23I-0053 | Area 1 owner | not signed yet: pending review in F1 |
| 24P-3039 | Area 2 owner | not signed yet: pending review in F1 |
| 24I-3061 | Area 3 owner | not signed yet: pending review in F1 |

## 16. Change log

Keep this updated. Every change to scope, schedule, criteria or risk levels gets a new version.

| Version | Date / time | Change | Reason | By |
|---|---|---|---|---|
| 1.0 | 2026-11-29 | Initial plan: scope, risk-based approach, levels, roles, environment (incl. ENV-01), test data, hour-level schedule with follow-up, entry/exit/suspension criteria, deliverables | Plan baseline before execution run 1 | Test management (shared) |
| 1.1 | 2026-11-29, after CP-3 (16:10) | **What changed during execution.** (1) *Schedule:* started 13:45. The work was done by an AI coding agent with six parallel area sub-agents (≈ 14:45–15:45), so the working-day plan finished at T0 + 2:25. CP1–CP4 were replaced by checkpoints CP-1 14:45, CP-2 15:45, CP-3 16:10, reported in one [progress report](progress-report.md). No de-scope step was applied. (2) *Roles:* the coordinator is the AI agent working for M1; human involvement on the day was ≈ 20 min (M1). (3) *Entry criteria:* EN-1 was met late. Risk register v1.0 and this plan were committed at 14:53, after the area work had started, and are not yet agreed by M2/M3. (4) *Approach as executed, which differs from §4–§5 and the EC methods:* EC-3 load measured on the read `GET /api/stock/products/1` (10 s ramp + 60 s steady, 1 and 5 VUs), not on the add → consume → GET mix; EC-5 run as 20 decisions over 3 subjects instead of 40 cells (no by-barcode routes, no forged cookie); the API contract has 8 of the 10 planned endpoints (no by-barcode add/consume); EC-9 measured with a storage-fault double and a 2 s lock instead of a process kill; EC-4 axe on 2 of 3 states (initial, product picked); UC-01 double submit not automated; Infection with 4 custom operators instead of 2 and a CI gate of MSI ≥ 97 %; Lighthouse on all five screens. (5) *Targets:* **none changed.** Every EC is evaluated against its v1.0 target, and EC-3 against the stricter 1000 ms, not Area 3's own 1500 ms. (6) *Fixes:* DEF-01 fixed via PR #2 (merged 16:08, `4640da8`); the other P1 defects (DEF-02…DEF-05) are pending a decision. The demo PR #1 is blocked by the gate. (7) *Risk re-score:* see [risk-register.md §6](risk-register.md#6-residual-risk-after-testing-v11) (PR-03/PR-05/PJ-04 → VH). (8) *Deliverables:* evidence in `docs/sqe/evidence/`, the progress report and the [completion report](completion-report.md). The Area 2/3 work is still uncommitted (F1). Release recommendation: **No-go (HOLD)** | (1) The schedule outran the plan. (3)–(4) The plan was written in parallel with the area work, so the areas did not take its details; the differences were found at consolidation (CP-3). They are recorded here instead of being approved after the fact, and the missing items go to F1 or to residual risk | Coordinator (AI agent for M1 23I-0053); review by all three members pending |
