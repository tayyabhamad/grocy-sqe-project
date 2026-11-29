# Test progress report #1 — checkpoints CP-1, CP-2, CP-3 (2026-11-29)

Structure: [progress-report-template.md](progress-report-template.md). Plan: [test-plan.md](test-plan.md).
Values come from the evidence files and the GitHub Actions runs named below. Where a value was not measured,
the cell says so and gives the reason.

| Field | Value |
|---|---|
| Report no. / date / time | #1 / 2026-11-29 / 16:10 (T0 + 2:25, T0 = 13:45). It covers three checkpoints in one report |
| Period covered | S0–S5 as executed: 13:45–16:10. The follow-up F1–F3 is not covered |
| Plan version | SQE-TP-01 v1.0. The v1.1 change-log entry ([test-plan.md §16](test-plan.md#16-change-log)) is written from this report |
| Commit under test | Area runs: product code = baseline `fe207d6` (= upstream `146f73a`), plus the uncommitted `/consume` screen fix in `views/consume.blade.php` for the usability "after" run. After-fix re-runs: `186e453` (DEF-01 fix), merged into `main` as `4640da8`. CI: `5af2a62` (run 46254966341, full gate green) and `4640da8` (post-merge run 46255745215, listed in [ci-quality-gate.md](../area1/ci-quality-gate.md)) |
| Environment | Local: Windows 11 Pro, PHP 8.5.13, SQLite 3.53.4 (DLL swapped, ENV-01). CI: `ubuntu-24.04`, PHP 8.5. `ci.yml` prints `sqlite_version()` in every run log, but the value was not copied into the repository, so it is not recorded here |
| Author | Coordinator: the AI coding agent (Claude Code) working for Member 1, 23I-0053 ([ai-use-record.md](../ai-use-record.md)). Not yet reviewed by the other two members |
| **Overall status** | **Red**: an S1 defect is open (DEF-02), and under the status rule an open S1 alone makes the report Red. The schedule itself is far ahead: all working-day tasks were done at T0 + 2:25 against a 5–6 h window |

Status rule (template): **Green** = on plan at this control point. **Amber** = behind by ≤ 30 min, or an exit
criterion is at risk. **Red** = behind by > 30 min, an S1 is open, or a suite is suspended.

## 0. Why checkpoints and not weeks

The project ran in **one session on one day**, so a weekly report would have a single entry and would hide all
the in-day control. The plan already used hour-level control points (CP1 at T0 + 1:30 to CP4 at T0 + 5:15,
[test-plan.md §9](test-plan.md#9-schedule)). The day turned out even shorter than planned. An AI coding agent
did the work and ran six area sub-agents in parallel, so the day's work was finished at T0 + 2:25, before CP2
was even due. The planned control points therefore never fell due. Instead, the coordinator held three
checkpoints at the points where the work came together:

| Checkpoint | Clock (T0+) | What had just happened |
|---|---|---|
| **CP-1** | 14:45 (1:00) | Environment, seed/reset and the SonarQube CI baseline were ready, and the six area agents were starting. Entry criteria checked |
| **CP-2** | 15:45 (2:00) | All six area agents had finished: first execution of every suite, and the area defect records written (48 source records) |
| **CP-3** | 16:10 (2:25) | Integration done: CI gate green on `main`, PR #1 blocked by the gate, PR #2 (DEF-01 fix) merged at 16:08. Go/no-go material available |

Human involvement up to CP-3 was about 20 minutes of approvals and decisions by Member 1. The other two members'
commits and the viva preparation come after this session (F1–F3).

## 1. Summary

* **Done:** every working-day WBS task of areas 0–3 and the six use cases. On top of that: the CI quality
  gate, a pull request blocked by the gate ([PR #1](https://github.com/tayyabhamad/grocy-sqe-project/pull/1))
  and a documented fix pull request ([PR #2](https://github.com/tayyabhamad/grocy-sqe-project/pull/2):
  red run 46255357440 after the test commit, green runs 46255454680 (CI gate) and 46255454682 (E2E) after the
  fix, merged at 16:08 as `4640da8`).
* **Most important finding:** two S1 data-integrity defects in undo (risk PR-04, the only Very-high risk).
  - DEF-01 (A-02): undo of a partly consumed purchase. Fixed, and verified by CI through PR #2.
  - **DEF-02:** undoing one purchase deletes the merged stock of another identical purchase. Still **open**.
* **Defects:** 36 unique (2 S1, 11 S2, 15 S3, 8 S4) from 48 source records; 35 open, 1 closed, 0 reopened.
* **Biggest deviation:** the plan (commit `9fe4bab`, 14:53) was written in parallel with the area work, which
  started at ≈14:45. As a result, several planned measurements were done differently or not at all:
  - EC-3 used a read-only load;
  - EC-5 ran 20 of the 40 planned cells;
  - EC-9 used fault injection instead of a process kill;
  - the by-barcode endpoints were not tested.

  A second deviation: the Area 2 work, the Area 3 work, UC-03…UC-06 and the `/consume` fix are still
  uncommitted, so they are not in CI yet (PJ-02).
* **Decision needed:** the release recommendation is **HOLD (No-go)**, because an S1 is open. The team also
  has to decide, for each of the four P1 defects without a fix (DEF-02…DEF-05), whether to fix it or defer
  it explicitly.

## 2. Planned vs actual per area

**Units.** *Planned E* is the PERT expected value in **human person-hours (ph)** from
[estimation.md](estimation.md). *Actual* is the **elapsed wall-clock time of the AI agent** that did the
work, in hours. It is not person-hours, so the variance shows the scale of the difference, not the accuracy of
the estimate (see [estimation.md §5](estimation.md#5-actuals-and-variance-to-be-completed-at-f2)). One agent
automated all six use cases, so tasks 1.6, 2.5 and 3.1 are reported in their own row and left out of the area
rows.

| Area | Owner | Planned E (ph) | Actual (agent h) | Variance (h) | Tasks done / planned | Tests designed / planned | Executed / designed | Pass | Fail (expected-fail) | Blocked | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 Shared foundation | All | 2.58 | 0.53 (13:45–14:17) | −2.05 | 3/3 | — | — | — | — | — | G |
| 1 Static, white-box, mutation, CI (1.1–1.5) | M1 23I-0053 | 4.33 | 1.87 (Sonar 0.20 + agent 1.02 + integration 0.65) | −2.46 | 5/5 | not computable¹ | 125/125 unit tests; 353/353 mutants | 121 | 4 (known-defect group D-A1-02…05) | 0 | G |
| 2 API, integration, data gen (2.1–2.4) | M2 24P-3039 | 2.96 | 0.75 | −2.21 | 4/4 | not computable¹ | 365/365 | 279 | 86 (strict xfail) | 0 | A: not committed; by-barcode endpoints not covered |
| 3 Usability/a11y, security, perf (3.2–3.4) | M3 24I-3061 | 3.21 | 1.60 (0.75 + 0.85) | −1.61 | 3/3 | not computable¹ | all designed checks run (table below) | see below | see below | 0 | A: EC-9 process kill not run; 20 of 40 matrix cells; fix uncommitted |
| UC-01…UC-06 (1.6, 2.5, 3.1) | M1, M2, M3 | 1.63 | 0.53 | −1.09 | 3/3 | not computable¹ | 41/41 | 36 | 5 (`test.fail()`) | 0 | A: UC-03…06 uncommitted |
| TM Test management (TM.1–TM.3) | Shared | 1.83 | ≥ 0.40² | not computable² | 3/3 (TM.4 is follow-up) | — | — | — | — | — | G |
| R Reporting (R.1) | Coordinator | 0.54 | not timed³ | — | 1/1 (R.2 partly, R.3 not started) | — | — | — | — | — | A |
| **Total (working day)** | | **17.08** | **5.68 timed agent-hours** (2.42 h elapsed; ≈ 0.33 human ph) | **−11.40** | | | | | | **0** | |

¹ The plan sets techniques and depth per risk level, not counts of test cases, so "designed / planned" has no
denominator.
² The test-management agent took 24 min (plan, estimation, risk register, exit criteria, GQM, defect process).
The defect consolidation (defect log, RCA, Pareto, traceability) was not timed separately.
³ This report and the completion report are written after CP-3 and were not timed.

Results per suite (final local runs, after the fix where a re-run was made):

| Suite | Tests / checks | Pass | Expected-fail / not met | Unexpected failures | Evidence |
|---|---|---|---|---|---|
| Unit (PHPUnit 13, Xdebug path coverage) | 121 default + 4 known-defect | 121 | 4 (D-A1-02…05) | 0 | [unit-tests.md](../area1/unit-tests.md), [coverage.md](../area1/coverage.md) |
| Mutation (Infection 0.35, 4 custom operators) | 353 mutants | 341 killed + 2 timed out | 10 escaped, all equivalent | — | [mutation.md §5b](../area1/mutation.md) |
| SonarQube Community 26.11 | quality gate | passed (run 46254966341) | — | — | [static-analysis.md](../area1/static-analysis.md) |
| API (pytest) | 365 | 279 | 86 strict xfail (16 defects before the fix, D-A2-08 markers removed after) | 0 | [api-testing.md](../area2/api-testing.md) |
| E2E (Playwright, Chromium) | 41 | 36 | 5 `test.fail()` | 0 | [automation.md](../usecases/automation.md) |
| Usability / a11y (Playwright) | 8 | 4 | 4 `test.fail()` (UX defects) | 0 | [usability.md](../area3/usability.md) |
| Access matrix (Playwright) | 20 decisions | 19 | 1 mismatch (AC-12) | — | [security.md §2](../area3/security.md) |
| Security controls | 10 checks | 4 meet | 6 do not meet | — | [security.md §4](../area3/security.md) |
| k6 load (attempt 3) | 4 runs + 1 diagnostic | 4/4 PASS | — | 0 failed requests | [performance.md §2](../area3/performance.md) |
| Recovery (pytest + fault injection) | 5 | 3 | 2 strict xfail (DEF-08) | 0 | [performance.md §3](../area3/performance.md) |

Use-case automation:

| UC | Owner | Planned by | Automated? | Last run result (local, after the fix) | In CI? |
|---|---|---|---|---|---|
| UC-01 Receive purchased stock | M1 | S2 | yes, 6 tests | 6 pass | yes (`e2e.yml`; spec committed) |
| UC-02 Undo a stock booking | M1 | S2 | yes, 7 tests | 7 pass. UC-02-EXC3 turned from expected-fail to pass with PR #2 | yes |
| UC-03 Consume stock | M2 | S2 | yes, 7 tests | 6 pass, 1 expected-fail (DEF-16) | no: spec not committed yet (F1) |
| UC-04 Consume with options | M2 | S2 | yes, 5 tests | 4 pass, 1 expected-fail (DEF-03) | no: not committed |
| UC-05 Tare-weight weigh-in | M3 | S2 | yes, 8 tests | 7 pass, 1 expected-fail (DEF-15) | no: not committed |
| UC-06 Role-restricted handling | M3 | S2 | yes, 8 tests | 6 pass, 2 expected-fail (DEF-14/DEF-16, DEF-05) | no: not committed |

Control points:

| Control point | Planned (T0+ / clock) | Actual (T0+ / clock) | Met? | Note |
|---|---|---|---|---|
| CP1 entry criteria | 01:30 / 15:15 | 01:00 / 14:45 (CP-1) | partly | EN-2…EN-5 met by 14:24: the instance migrates after the SQLite DLL swap; seed and golden DB exist; the worked-example smoke passes (purchase 10 → consume 4 → consume 7 rejected → stock 6); tools installed (commit `9022980`). **EN-1 only half met:** the test basis was baselined at 14:18, but risk register v1.0 was committed at 14:53, after the area work had started, and the other two members have not agreed it |
| CP2 mid-point | 03:30 / 17:15 | 02:00 / 15:45 (CP-2) | yes, early | Never behind, so the de-scope order was not used |
| CP3 progress report #1 | 04:30 / 18:15 | 02:25 / 16:10 (CP-3) | yes | This report; the risk re-score is in §5 |
| CP4 go/no-go | 05:15 / 19:00 | merged into CP-3 | partly | The go/no-go material exists (§4, [completion-report.md](completion-report.md)). The final run on the submission commit (F2) waits for the teammates' commits |

## 3. Defects

| Measure | S1 | S2 | S3 | S4 | Total |
|---|---|---|---|---|---|
| New, start → CP-1 (13:45–14:45) | 0 | 1 (DEF-06, ENV-01) | 0 | 0 | 1 |
| New, CP-1 → CP-2 (14:45–15:45) | 2 | 10 | 15 | 8 | 35 (from 47 area records) |
| New, CP-2 → CP-3 | 0 | 0 | 0 | 0 | 0 |
| Open at CP-3 (incl. deferred) | 1 | 11 | 15 | 8 | **35** |
| Fixed, awaiting verification | 0 | 0 | 0 | 0 | 0 |
| Verified / closed | 1 (DEF-01, 16:08) | 0 | 0 | 0 | 1 |
| Reopened | 0 | 0 | 0 | 0 | 0 |

The area records have no timestamps, so arrival per checkpoint is taken from when each area agent ran. The
severities are the consolidated ones from [defect-log.md](../defects/defect-log.md). GitHub issue numbers
are in the log's "Issue" column.

Notable defects (S1/S2, and those linked to PR-04, A-01, A-02, A-03 or a CR):

| DEF | Title (short) | Sev / Prio | Category | Risk | Triage decision | Status at CP-3 |
|---|---|---|---|---|---|---|
| DEF-01 | Undo of a partly consumed purchase accepted (A-02, CR-06) | S1 / P1 | data-integrity | PR-04 | fix now | **closed (fixed, verified): PR #2** |
| DEF-02 | Undo of one purchase deletes another purchase's merged stock | S1 / P1 | data-integrity | PR-04 | fix now (rule 4) | open: no fix started |
| DEF-03 | Consume from a specific entry checked against the product total (CR-01) | S2 / P1 | data-integrity | PR-05 | fix now | open |
| DEF-04 | Tare consume above tare + stock still consumes (CR-05) | S2 / P1 | data-integrity | PR-03 | fix now | open |
| DEF-05 | Stack traces and absolute paths in API errors (A-03, CR-03) | S2 / P1 | information-disclosure | PR-07 | fix now | open |
| DEF-06 | SQLite 3.54.1 breaks migration 0210 (ENV-01) | S2 / P1 | environment | PR-14 | fix the environment (CAPA-01) | open: contained by the DLL swap |
| DEF-07 | Duplicate booking on retry (A-01) | S2 / P2 | data-integrity | PR-08 | defer | open |
| DEF-08 | Bookings not atomic (CR-04) | S2 / P2 | reliability | PR-09 | defer (needs explicit team acceptance) | open |
| DEF-09, -10, -11 | Amount field 3 px; fields without names; icon links without names | S2 / P2 | usability, accessibility | PR-10 | defer (fixed on `/consume` only, uncommitted) | open |
| DEF-12 | Stock stored at a non-existent location when a due date is sent | S2 / P2 | validation | PR-13 | defer | open |
| DEF-13 | Wrong JSON type → unhandled TypeError → HTTP 500 (CR-09) | S2 / P2 | validation | PR-13 | defer | open |
| DEF-14 | Pages without a server-side permission check (CR-07) | S3 / P2 | authorisation | PR-06 | defer | open |
| DEF-23 | `transaction_type` ignored, misspelled key (CR-02) | S3 / P2 | validation | PR-13 | defer | open |

Assumption and code-review confirmations:

| Item | Confirmed / refuted / open | Evidence |
|---|---|---|
| A-01 duplicate booking on retry | confirmed | DEF-07: API-DUP-01 (2 bookings, stock 20), API-DUP-02 |
| A-02 undo of a partly consumed purchase | confirmed → **fixed** | DEF-01: UT-KD-01, API-ST-04, API-XW-03, UC-02-EXC3 before the fix; UT-BR04-25 and the three API/E2E tests pass after PR #2 |
| A-03 error details in API errors | confirmed | DEF-05: API-SEC-02/03/04/10, SC-03, AC-10, UC-06-EXC3-D |
| CR-01 consume with `stock_entry_id` | confirmed | DEF-03 |
| CR-02 `transaction_type` / `transactiontype` | confirmed | DEF-23 |
| CR-03 error details switched on | confirmed | DEF-05 |
| CR-04 no DB transaction | confirmed by fault injection | DEF-08 (recovery test) |
| CR-05 tare `abs()` and an unchecked converted amount | confirmed | DEF-04 (`abs()` class), DEF-34 (zero net amount gives a misleading message) |
| CR-06 undo dependency check | confirmed → fixed | DEF-01 |
| CR-07 pages without a permission check | confirmed | DEF-14 (AC-12, UC-06-EXC1-D) |
| CR-08 "unopened" in the rejection message | open: the text was seen (UC-03-EXC3), but no area raised a defect, so it is not counted | [defect-log.md §6](../defects/defect-log.md) |
| CR-09 non-numeric input → 500 | confirmed | DEF-13 |

## 4. GQM metric snapshot

Definitions are in [gqm.md](gqm.md). "Before the fix" means the area final runs (CP-2) and CI run 46254966341.
"After the fix" means CP-3, after PR #2. Expected-fail tests count as failed (gqm §3.3).

| Metric | Target | Before the fix (CP-2) | After the fix (CP-3) | Trend | Interpretation |
|---|---|---|---|---|---|
| M1.1 Requirements coverage | 100 % | 15/15 = 100 % | 15/15 = 100 % | = | Every FR/BR has at least one passing test (EC-7 met) |
| M1.2 Fully passing requirements | reported | 1/15 = 6.7 % (BR-02) | 1/15 = 6.7 % | = | 14 requirements still carry an expected-fail test. FR-09/BR-04 lost DEF-01 but keep DEF-02 |
| M1.3 Defect density, `StockService.php` | — | 10 / 1.585 KLOC = **6.31 defects/KLOC** | 6.31 | = | Density counts defects found, fixed ones included. The 10 include both S1s: 2 S1, 5 S2, 2 S3, 1 S4 |
| M1.4 Test pass rate, overall (unit + API + E2E + usability + recovery) | reported | 437/542 = 80.6 % | 443/544 = 81.4 % | ↑ | No unexpected failures in any suite: every non-passing test documents a known defect |
| M2.1 / M2.2 Statement / branch coverage, BRC | 100 % / 100 % | 100 % / 100 % | 100 % / 100 % | = | AddProduct raw 81.82 % / 86.44 %: 20 label-printer lines and 8 branches are out of scope. Whole `StockService.php` 61.1 % lines (SonarQube CI) |
| M2.4 MSI (BRC) | ≥ 80 % (EC-2); CI gate ≥ 97 % | 97.06 % local, 97.35 % CI (340 mutants); baseline 92.94 % | 97.17 % (353 mutants) | ↑ vs local | All 10 survivors are equivalent. The fix added one new equivalent mutant (L1505 `>` → `>=`) |
| M3.1 Access-matrix conformance | 100 % | 19/20 = 95 %; 1 recorded allow (AC-12 page render), 0 state-changing allows | not re-run | = | Every denied write was refused with no stock change. The page itself is unguarded (DEF-14) |
| M3.3 / M3.4 p95 / failure rate at 5 VUs | ≤ 1000 ms / < 1 % | 59.1 ms and 320.0 ms / 0.0 % | not re-run (the fix does not touch the read path) | = | Met by a wide margin, but only for the read operation (EC-3 deviation) |
| M3.6 Serious + critical axe violations, `/consume` | 0 | before the fix: 6 rules / 17 nodes (product picked: 6 / 19); after: 0 / 0. Lighthouse 54 → 100 | same | = | Met on the fixed screen. The fix is still uncommitted |
| M4.1 Reopen rate | < 10 % | 0/0, not defined | 0/1 = 0 % | — | Only one defect has been closed so far |

Exit-criteria outlook:

| Criterion | On track? | Note |
|---|---|---|
| EC-1 (RC-1) | **no** | EC-1a met (100 %/100 %). EC-1b not met: 5 open S1/S2 on BR-01/BR-04 (DEF-02, -03, -08, -09, -13) |
| EC-2 | yes | MSI 97.17 %, 0 escaped mutants on L120/L372/L418 |
| EC-3 (RC-2) | yes for (a) and (b) | (c) the invariant after load was not measured: the load was read-only |
| EC-4 | yes | On `/consume` in the initial and product-picked states. The validation-error and success states were not audited |
| EC-5 (RC-3) | **no** | 19/20, and only 20 of the 40 planned cells |

## 5. Risk update

Re-scored with the scales of [risk-register.md §1](risk-register.md#1-scales-and-levels). A confirmed open defect
raises L to 5. The full residual table is in [risk-register.md §6](risk-register.md#6-residual-risk-after-testing-v11).

| Risk | Previous L × I = score (level) | New L × I = score (level) | Reason | Depth change |
|---|---|---|---|---|
| PR-04 | 5 × 5 = 25 (VH) | 5 × 5 = 25 (VH) | DEF-01 fixed; DEF-02 (S1) confirmed and open | Stays VH. Add the 1-switch sequence "two identical purchases → undo one" to every level (it exists only as SC-10) |
| PR-03 | 4 × 4 = 16 (H) | 5 × 4 = 20 (VH) | DEF-04 confirmed | H → VH: on a re-test, add the abs() class to the E2E flows (UC-05 has it only as a UI rejection) |
| PR-05 | 4 × 4 = 16 (H) | 5 × 4 = 20 (VH) | DEF-03 confirmed at unit, API and E2E | H → VH: add a state check of the selected entry after every restricted consume |
| PR-08 | 4 × 3 = 12 (H) | 5 × 3 = 15 (H) | DEF-07 confirmed | UI double-submit (UC-01) still to be automated |
| PR-09 | 2 × 5 = 10 (H) | 3 × 5 = 15 (H) | DEF-08 confirmed by fault injection; the trigger is still a storage fault | Add the process-kill variant (EC-9a) |
| PR-10 | 3 × 3 = 9 (M) | 5 × 3 = 15 (H) | 16 merged a11y issues; DEF-09/10/11 are S2; only `/consume` is fixed | M → H: add a keyboard walkthrough of W2 and a check of the fix on the other screens |
| PR-13 | 4 × 2 = 8 (M) | 5 × 3 = 15 (H) | 8 confirmed defects, some of which store invalid values with a stock change (DEF-12, -21, -25) | M → H: decision tables for present-but-invalid fields |
| PR-02 | 3 × 4 = 12 (H) | 1 × 4 = 4 (L) | The BR-02 decision passed exhaustively (36 + 2 API rows, 13 unit rows, MC/DC A–D, 2 E2E flows) | H → L: regression only |
| PR-12 | 3 × 3 = 9 (M) | 2 × 3 = 6 (M) | 0 PHP advisories; 1 moderate front-end advisory that is not reachable | — |
| PJ-01 | 4 × 4 = 16 (H) | 1 × 4 = 4 (L) | The day's work finished at T0 + 2:25 | closed for the working day |
| PJ-03 | 4 × 3 = 12 (H) | 3 × 3 = 9 (M) | Seven tool problems occurred and all were resolved (§6) | — |
| PJ-04 | 3 × 4 = 12 (H) | 5 × 4 = 20 (VH) | The members have spent about 20 min on the work and have not yet run or studied the areas | Run F3 as a full walkthrough per area |

Also lowered: PJ-05 3 × 3 = 9 → 2 × 3 = 6 (M). It stays Medium: reset per test, retries 0, 0 flaky, and the one
contaminated measurement (k6 attempt 2) was caught and repeated. Unchanged: PR-01 (10 H), PR-06 (10 H), PR-07 (15 H),
PR-11 (9 M), PR-14 (12 H), PR-15 (3 L), PJ-02 (16 H). New risk proposed: **PR-16 "API error contract / robustness"** (DEF-24, DEF-26,
DEF-36), L 5 × I 3 = 15 (H), pending the team's agreement. Closed risks: none. PJ-01 is closed for the working day
only.

## 6. Deviations and control actions

| # | Deviation (what differs from plan) | Impact | Control action (catalogue) | Owner | When | Status |
|---|---|---|---|---|---|---|
| 1 | ENV-01: PHP 8.5.13's bundled SQLite 3.54.1 rejects migration 0210 and product inserts, so no instance could be created | EN-2 blocked; every suite blocked | **Suspend / resume** (test-plan §12) + **raise a CAPA** (CAPA-01): swap in the 3.53.4 DLL, pin it in `01-setup.md`, recreate the instances with `up` | M1 / coordinator | 13:50–14:17 | done; preventive guard proposed |
| 2 | SonarQube: the baseline run reported 12 bugs, but the first gated run on `main` reported 15 with no upstream change. Cause: only `main` saw a `tsconfig.json`, so the type-aware rule `javascript:S3403` added 3 bugs in unchanged upstream JavaScript | The quality gate failed for a measurement reason, not a quality reason | **Correct the measurement, not the target.** One pinned `sonar-tsconfig.json` for both analyses; baseline re-measured (15 bugs; all other metrics unchanged); gate `bugs > 15`. The first baseline is kept as evidence | M1 | 15:35–15:59 | done ([static-analysis.md](../area1/static-analysis.md), "Measurement consistency") |
| 3 | k6 attempt 2 ran while the other suites used the same PC (p95 164 / 122 / 79 / 645 ms). Attempt 1 had crashed in the runner's console output | The results did not compare like with like (PJ-05) | **Suspend / resume a suite:** fix the runner, repeat all four runs on an otherwise idle machine (attempt 3, 15:28–15:34). Then a **diagnostic run** for the slow 5-VU mode: R4 alone after a 10-min cool-down while sampling `TIME_WAIT` sockets (14 → 1,699 of 16,384 ports; 31.1 req/s, p95 209.8 ms). The port-exhaustion hypothesis was **rejected** | M3 | 15:28 onward | done; the cause of the bimodal 5-VU behaviour is still unproven |
| 4 | The first, broader DEF-01 fix (every later booking counts as dependent, for every booking type) made the existing test UT-MK-08 fail | Regression in the undo of other booking types | **Narrow the fix, never the test** (defect-management §3: "A fix never changes a test's expected result"). Only stock-creating bookings (purchase, positive inventory correction) count every later active booking; the other types keep the upstream rule (commit `186e453`). Result: 121 tests green, coverage 100 %, MSI 97.17 % | M1 | between the test commit `58fa7e7` (15:41) and the fix commit `186e453` (16:04) | done |
| 5 | PR #1's description did not match the failure CI reported. It expected the untested-code coverage failure; CI showed `unit-tests` failing because the untested 1000-unit consume limit regressed 4 BR-03 tare-weight tests, and `mutation` refusing to run on a red suite | Evidence would have misdescribed the gate | **Correct the record:** the PR description and [ci-quality-gate.md](../area1/ci-quality-gate.md) now state the failure CI actually showed (run 46255317192). The PR stays open and blocked by branch protection | M1 | after run 46255317192 (PR #1 commit `890274b`, 15:59) | done |
| 6 | The plan (14:53) was committed after the area work started (≈14:45). As a result, the area designs did not take the plan's details: EC-3 used a read-only GET with 10 s + 60 s and Area 3's own limits (≤ 500 ms at 1 VU, ≤ 1500 ms at 5 VUs); EC-5 ran 20 of 40 cells; the API contract has 8 of the 10 planned endpoints (no by-barcode routes); EC-9 used a storage fault instead of a process kill; EC-4 axe ran 2 of 3 states; the UC-01 double-submit was not automated | EX-1 not met; RC-2/RC-3 partly measured | **No target was changed.** Every criterion is evaluated against the v1.0 target, and the stricter one is used (EC-3: 1000 ms). The missing items **move to the follow-up** (F1), or stay as residual risk if the owners do not add them. Recorded in test-plan v1.1 | Coordinator; owners M2/M3 | CP-3 | open (F1) |
| 7 | Area 2, Area 3, UC-03…UC-06, `area2-api.yml`, `area3-quality.yml` and the `/consume` screen fix are uncommitted | Those suites do not run in CI. The repository history does not yet show the owners' work (PJ-02) | **Move to the follow-up F1:** each owner reviews, runs and commits their own area from their own account. No work is re-attributed | M2, M3 | F1 | open |
| 8 | E2E run 1: UC-02-EXC3 failed before its defect assertion, because the helper looked for `.toast` while Grocy's toastr uses `alert` | One expected-fail test failed for the wrong reason | Logged as a **test defect**: selector fixed (`ui.anyToast`), suite re-run; both runs are kept | UC owners | before CP-2 | done |
| 9 | ZAP attempts 1 and 2 were incomplete (the purchase was not submitted under the slower proxy; then the run timed out on the toast) | Partial passive coverage of W2 | Re-run (attempt 3) after waiting for form validity and asserting the booking response; the earlier attempts are kept | M3 | before CP-2 | done (843 messages) |
| 10 | Infection on Windows: `--coverage-xml` broke at the space in "Semester 6", and the HTML reporter failed when a custom mutator sat behind an `ignore` list. Mutator v1 also produced stillborn mutants ("Invalid parameter number") | Mutation results were at risk of being invalid | No `tmpDir`; the scope is carried inside the custom operators; operator v2 keeps the SQL placeholders. A fair before/after comparison is recorded as `baseline-v2` | M1 | before CP-2 | done |

De-scope steps from test-plan §9.3: **none applied**. No control point was behind, so the trigger never fired.
Lighthouse even ran on all five screens instead of one.

## 7. Plan for the next period (follow-up)

| Session | Planned work | Owner | Expected output |
|---|---|---|---|
| F1 | Review, run and commit your own area: tests/team/api, the Area 2/3 docs and evidence, UC-03…UC-06 specs, the two workflows, the `/consume` fix. Check `sqlite_version()` = 3.53.4 first | M2 24P-3039, M3 24I-3061 (M1 for Area 1) | Commits from each owner's account; Area 2/3 and all six UCs green in CI |
| F1 | Decide on DEF-02…DEF-05 (P1 without a fix): fix them (DEF-02 subtract instead of delete; DEF-04 reject gross > stock + tare; DEF-05 one config line; DEF-03 compute the limit from the filtered entries), or record an explicit deferral | all three (four-eyes for S1/S2) | Triage decisions in the issues; fixes through pull requests |
| F1 | Re-run SC-10 after the DEF-01 merge, so DEF-02 is confirmed on the fixed code (by code reading it is not fixed) | M3 | SC-10 evidence after the merge |
| F1 | Optionally add the missing planned measurements: process-kill recovery (EC-9a); by-barcode routes; the forged-cookie subject; the k6 write mix with the invariant; the axe validation/success states; the UC-01 double submit | M2, M3 | Closes the EX-1 gap, or the residual risk stays as reported |
| F1 | Four-eyes confirmation of the S1/S2 triage and of the DEF-01 verification by a member other than the fixer | M2 or M3 | Comment on the DEF-01 issue |
| F2 | Final run on the submission commit (CI + local); refresh this report's values; finish the completion report | Coordinator | Report #2 or an update of this one |
| F3 | Walkthrough per area; the backup explains it back; demo rehearsal | all | Viva readiness (PJ-04) |

## 8. Decisions needed

* **Release recommendation: HOLD (No-go).** Options: No-go now (recommended; required by exit-criteria §5 while an
  S1 is open), or fix DEF-02 and re-evaluate at F2. By all three members, at F1.
* **P1 defects without a fix (DEF-02, DEF-03, DEF-04, DEF-05):** fix each one, or record an explicit deferral.
  Recommended: fix DEF-02 and DEF-05 (both local), and decide on DEF-03 and DEF-04 together with PR-03/PR-05. By all
  three, at F1.
* **DEF-08 deferral (High risk PR-09):** the team must accept it explicitly (rule 5), with the workaround in
  rca.md CAPA-03. By all three, at F1.
* **The missing planned measurements (deviation 6):** add them in F1, or accept them as residual risk in the
  completion report. By the owners M2/M3.

## 9. Changes to the plan (feed the test-plan change log)

| Change | Version it goes into |
|---|---|
| Actual start 13:45. Control points CP1–CP4 replaced by checkpoints CP-1 14:45, CP-2 15:45, CP-3 16:10 | v1.1 |
| Coordinator role held by the AI coding agent for M1 | v1.1 |
| Executed deviations (deviation 6), recorded without changing any target | v1.1 |
| Evidence folder `docs/sqe/evidence/`; this report; [completion-report.md](completion-report.md) | v1.1 |
| DEF-01 fixed through PR #2; the other P1s pending a decision | v1.1 |
