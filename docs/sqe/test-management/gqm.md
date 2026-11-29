# GQM — Goals, Questions, Metrics

| Item | Value |
|---|---|
| Version | 1.1 — 2026-11-29: values filled at CP-3 (16:10), after the DEF-01 fix. Definitions unchanged from 1.0 |
| Method | Goal-Question-Metric (Basili). Each goal is stated with its object, purpose, quality focus, viewpoint and context |
| Collected | At each progress report (snapshot) and at the final run (F2). The coordinator fills in the values |
| Linked | [exit-criteria.md](exit-criteria.md) targets, [progress-report-template.md](progress-report-template.md) §4 |

## 1. Goals

| Goal | Analyse … | for the purpose of … | with respect to … | from the viewpoint of … | in the context of … |
|---|---|---|---|---|---|
| **G1** | W1/W2 and undo of the Grocy 4.7.1 stock module | evaluation (release decision) | functional correctness and defect content | the inventory manager and the test team | the seeded local instances and the baseline commit `146f73a` |
| **G2** | the white-box test suite of the business-rule code (BRC) | evaluation | thoroughness and fault-detection power | the test team (Area 1) | PHPUnit 13 + Xdebug + Infection 0.35, local and CI |
| **G3** | W1/W2 as a running system | evaluation | security, performance, recoverability, accessibility | users (manager, clerk, keyboard/screen-reader users) and the operator | PHP built-in server on Windows, 5 VUs, passive security tools |
| **G4** | the test process | control | progress against plan, fix quality | the coordinator | one working day plus follow-up |

```mermaid
flowchart LR
    G1[G1 Functional correctness] --> Q11[Q1.1 Requirements demonstrated?] --> M11[M1.1 Requirements coverage]
    Q11 --> M12[M1.2 Fully passing requirements]
    G1 --> Q12[Q1.2 Defects relative to size?] --> M13[M1.3 Defect density]
    G1 --> Q13[Q1.3 Tests passing?] --> M14[M1.4 Test pass rate]
    G2[G2 Suite strength] --> Q21[Q2.1 Code exercised?] --> M21[M2.1 Statement cov.]
    Q21 --> M22[M2.2 Branch cov.]
    Q21 --> M23[M2.3 MC/DC cov.]
    G2 --> Q22[Q2.2 Faults detected?] --> M24[M2.4 MSI]
    G3[G3 Non-functional] --> Q31[Q3.1..Q3.6] --> M31[M3.1..M3.7]
    G4[G4 Process control] --> Q41[Q4.1 Fixes hold?] --> M41[M4.1 Reopen rate]
    G4 --> Q42[Q4.2 On plan?] --> M42[M4.2..M4.4]
```

## 2. Questions and metrics

### G1 — Functional correctness

| Question | Metric | Formula | Data source | Target | Value |
|---|---|---|---|---|---|
| Q1.1 How many requirements are shown to work? | **M1.1 Requirements coverage** | RC = \|{ r ∈ R : ∃ test t traced to r with verdict *pass* in the final run }\| / \|R\| × 100 %, where R = {FR-01…FR-11, BR-01…BR-04}, \|R\| = 15 | Traceability tags in test names/markers/groups (test-plan §4.5) joined with the final run's JUnit XML | 100 % (EC-7) | **100 %** (n = 15/15). Source: [traceability.md §2](traceability.md#2-requirements-coverage) |
| Q1.1 | **M1.2 Fully passing requirements** (guards against masking by M1.1) | \|{ r ∈ R : every executed test traced to r passes }\| / \|R\| × 100 % | same | reported, no target | **6.7 %** (1/15: BR-02 only). The other 14 each have at least one expected-fail test: FR-01…FR-11, BR-01, BR-03, BR-04. After the DEF-01 fix, FR-09 and BR-04 still have DEF-02 (SC-10) |
| Q1.1 | M1.2b Untested requirements | \|{ r ∈ R : no executed test traced to r }\| | same | 0 | **0** |
| Q1.2 How many defects does the in-scope code hold relative to its size? | **M1.3 Defect density** | DD = N_def / KLOC (see §3 for N_def and KLOC). Also reported per file: DD_service (StockService.php) and DD_api (StockApiController.php) | GitHub Issues (§3.1) + SonarQube `ncloc` (§3.2) | reported (no target; compared between files and techniques) | **DD_service = 10 / 1.585 KLOC = 6.31 defects/KLOC** (`services/StockService.php`, Sonar baseline ncloc 1,585). The 10: DEF-01, -02, -03, -04, -07, -08, -12, -25, -27, -34 (2 S1, 5 S2, 2 S3, 1 S4); the attribution rule is in §3.2. DD_api: 5 defects (DEF-13, -21, -22, -23, -35), but the ncloc of `StockApiController.php` was not exported by the Sonar baseline, so its density is not measured. The 9-file module holds 20 defects; its ncloc was not measured (§3.2). For context only: all 35 product defects / 26.286 KLOC (whole project ncloc) = 1.33 defects/KLOC |
| Q1.3 How much of the executed suite passes? | **M1.4 Test pass rate** | PR = passed / (passed + failed + errored) × 100 %, per suite and overall. Skipped and blocked are reported separately and are not in the denominator. Flaky tests (pass only on retry) count as failed | JUnit XML of each suite in the measured run (retries = 0) | reported per suite | After the fix: **unit 121/125 = 96.8 %** (4 known-defect tests D-A1-02…05); **API 279/365 = 76.4 %** (86 strict xfail); **E2E 36/41 = 87.8 %** (5 `test.fail()`); **NF: usability 4/8 = 50 %, recovery 3/5 = 60 %** (security reported as checks: access decisions 19/20 = 95 %, control checks 4/10 = 40 %); **overall 443/544 = 81.4 %** (unit + API + E2E + usability + recovery). Before the fix: unit 118/123 = 95.9 %, API 277/365 = 75.9 %, E2E 35/41 = 85.4 %, overall 437/542 = 80.6 %. Unexpected failures: **0** in every suite (flaky 0, skipped 0, blocked 0) |
| Q1.3 | M1.5 Execution progress | executed / planned test cases × 100 % | JUnit XML vs the planned counts in the progress report | 100 % for VH/H risks (EX-1) | **100 % of the designed tests executed** (0 skipped, 0 blocked). A plan-based ratio cannot be computed, because the plan fixed techniques, not test counts. Planned items that were never designed: process-kill recovery (PR-09), by-barcode routes and the forged-cookie subject (PR-06), the UC-01 double submit (PR-08), the k6 write mix (PR-11), the axe validation/success states (PR-10). So EX-1 is **not met** ([completion-report.md §3.2](completion-report.md#32-not-tested-with-reasons)) |

### G2 — Strength of the white-box suite

| Question | Metric | Formula | Data source | Target | Value |
|---|---|---|---|---|---|
| Q2.1 How much of the business-rule code runs under test? | **M2.1 Statement coverage** | executed executable lines in the BRC / executable lines in the BRC × 100 % | PHPUnit Clover/HTML report (Xdebug coverage mode), restricted to the BRC line ranges | 100 % (EC-1a) | **100 %** in every in-scope method, before and after the fix (121 tests). AddProduct raw 90/110 = 81.82 %, because of the 20 out-of-scope label-printer lines L227–240 and L280–293 (outside the BRC range L114–180). Whole `StockService.php`: 61.1 % lines (SonarQube CI; 61.70 % local Xdebug before the fix) |
| Q2.1 | **M2.2 Branch coverage** | covered branches / total branches in the BRC × 100 % (Xdebug branch/path analysis) | PHPUnit report with path coverage on | 100 % (EC-1a) | **100 %** in every in-scope method. AddProduct raw 51/59 = 86.44 %: the 8 missing branches are the label-printer ones (justified in [coverage.md §3](../area1/coverage.md)) |
| Q2.1 | M2.3 MC/DC coverage | independence pairs shown / conditions needing a pair, summed over the BRC decisions (e.g. L157: 4 conditions ⇒ 4 pairs, 5 tests) | Area 1 MC/DC tables, each row linked to a passing test | 100 % | **33/34 = 97.1 %**, counted by us from the baseline tables M1–M8 of [mcdc.md](../area1/mcdc.md); Area 1 gives no summed figure. The missing condition, L1505 c2 (`correlation_id != :3`), cannot have a pair: it has no independent effect, which is the white-box symptom of DEF-01. The fix adds a 3-condition decision with 3/3 pairs (UT-BR04-25/26/27, [unit-tests.md](../area1/unit-tests.md)) |
| Q2.2 How many injected faults does the suite detect? | **M2.4 Mutation Score Indicator (MSI)** | MSI = (killed + timed-out + errored) / (all generated mutants − skipped/ignored) × 100 %, as reported by Infection (`stats.msi` in the JSON log) | Infection 0.35 JSON/HTML log, mutants filtered to BRC lines | ≥ 80 % (EC-2) | **97.17 %** after the fix (353 mutants: 341 killed, 2 timed out, 10 escaped, all equivalent). Before the fix: 97.06 % local, 97.35 % CI (340 mutants). Baseline before the mutation-driven tests: 92.94 % (24 survivors, all analysed). The CI gate is ≥ 97 % |
| Q2.2 | M2.5 Covered-code MSI | defeated mutants / mutants on covered lines × 100 % (`stats.coveredCodeMsi`) | same | reported | **97 %** after the fix (Infection console, rounded); 97.06 % before |
| Q2.2 | M2.6 Escaped mutants on BR-01 limit lines | count of escaped, non-equivalent mutants on L120, L372, L418 | same | 0 (EC-2) | **0**: no survivor on L120, L372 or L418, before or after the fix |
| Q2.2 | M2.7 Custom-mutator kill ratio | killed / generated, per custom mutator | same | reported | **13/14** after the fix: TareWeightTermRemoval 5/5, LocationFilterRemoval 3/3, DependentBookingFilterRemoval 1/1, UndoneGuardRemoval 4/5 (the survivor, L1496, is equivalent). Before the fix (recheck): 12/13 |

### G3 — Non-functional quality

| Question | Metric | Formula | Data source | Target | Value |
|---|---|---|---|---|---|
| Q3.1 Is access control enforced? | **M3.1 Access-matrix conformance** | cells with observed = expected decision / 40 × 100 %; plus the count of unexpected allows | Playwright access-matrix report | 100 %, 0 (EC-5) | **95 %** (19/20 decisions: 9 allowed, 11 denied; 20 of the planned 40 cells run). **1** recorded unexpected allow: AC-12, the clerk can open `/consume` (page render only; the submit is refused with 403 and stock is unchanged, AC-11). Allows of a state-changing action: 0 |
| Q3.2 Do error responses leak internals? | M3.2 Disclosure count | number of error responses containing `error_details` / `stack_trace` / `file` / an absolute path | pytest negative corpus + ZAP passive report | 0 (EC-6) | **≥ 22** of the 95 error responses in the generated corpus carry `error_details` (stack trace, file, absolute path): all 13 HTTP 500s, all 3 HTTP 403s and the 6 content-type 400s. This is a lower bound, because responses are logged truncated to 400 characters (`case-log.json`). The 4 hand-written hygiene tests API-SEC-02/03/04/10 are xfail (DEF-05). ZAP: 0 High, and no Medium in the information-disclosure family |
| Q3.3 Is the system responsive under 5 users? | **M3.3 p95 latency** and **M3.4 unexpected failure rate** | p95 of `http_req_duration` (W1/W2); `http_req_failed` rate | k6 `--summary-export` JSON | ≤ 1000 ms; < 1 % (EC-3) | **5 VUs: p95 59.1 ms (R3) and 320.0 ms (R4); 0.0 %.** 1 VU: 13.2 / 13.3 ms; 0.0 %. Attempt 3 on an idle machine; 0 unexpected failures in 16,663 steady-state requests. Measured on `GET /api/stock/products/1` only (the read used by both workflows), not on the planned add → consume → GET mix |
| Q3.4 Does it recover consistently after a crash? | M3.5 Recovery time and invariant violations | seconds from kill to the first 200 on `/api/system/info`; products violating the reconciliation invariant | recovery script log + SQL | ≤ 60 s; 0 (EC-9) | **Recovery time: not measured.** The process-kill variant was not run; the test injected a storage fault (SQLite trigger) and a 2 s exclusive lock instead (the lock was absorbed in 2.14 s, HTTP 200). **Invariant violations: in 2 of 2 storage-fault runs** (W1 journal +6 vs stock 3; W2 journal net 1 vs stock 3), DEF-08 |
| Q3.5 Are the forms accessible? | **M3.6 Serious/critical axe violations** | count of axe violations with impact ∈ {critical, serious} on the fixed screen (3 states) | axe JSON; Lighthouse accessibility score as a supporting value | 0 (EC-4); Lighthouse ≥ 90 | `/consume`: **before 6 rules (3 critical, 3 serious) / 17 nodes** in the initial state and 6 / 19 with a product picked → **after 0 / 0** in both states. Lighthouse accessibility **54 → 100**. The validation-error and success states were not audited by axe. The other screens are unchanged: `/purchase` 64, `/stockjournal` 70, `/stockoverview` 70 |
| Q3.6 Are dependencies safe? | M3.7 Untriaged critical/high advisories | count from `composer audit` + `yarn audit` without a triage decision | audit JSON + triage table | 0 (EC-8) | **0**. Composer: 114 packages, 0 advisories. Yarn: 48 packages, 1 moderate (moment 2.30.1, CVE-2026-17495, fixed in 2.31.0), triaged as not reachable (DEP-01). No critical or high advisory |

### G4 — Process control

| Question | Metric | Formula | Data source | Target | Value |
|---|---|---|---|---|---|
| Q4.1 Do fixes hold? | **M4.1 Reopen rate** | RR = number of defects reopened at least once / number of defects closed as *fixed* at least once × 100 % (both counted over the whole project) | GitHub issue timeline: `reopened` events or the `status:reopened` label (§3.1) | reported; < 10 % desired | **0 %** (0/1: DEF-01 closed as fixed and not reopened). The GitHub issues were being filed at CP-3, so the timeline query of §3.1 could not be run yet; the value comes from the defect log and PR #2 |
| Q4.2 Are we on plan? | M4.2 Effort variance | (actual − E) / E × 100 % per area | [estimation.md](estimation.md) §4–5 | within E ± 2 SD | **Not within E ± 2 SD.** Per area, actual agent wall-clock against human-ph E: shared −79 %, Area 1 −57 %, Area 2 −75 %, Area 3 −50 %, use cases −67 %; working day 5.68 timed agent-hours against 17.08 ph (−67 %); human effort ≈ 0.33 ph (−98 %). The units differ (agent wall-clock vs person-hours); see estimation.md §5 |
| Q4.2 | M4.3 Schedule adherence | control points met on time / 4 | progress reports | 4/4 | **Not computable as defined.** The four planned control points never fell due: all the work was done at T0 + 2:25. Three checkpoints were held instead (CP-1 14:45, CP-2 15:45, CP-3 16:10), each ahead of the planned CP times. EN-1 was met late: the risk register was committed at 14:53, after the area work started ([progress-report.md §2](progress-report.md#2-planned-vs-actual-per-area)) |
| Q4.3 Which techniques find the defects? | M4.4 Defects per technique / level | confirmed defects found by each level (static, unit, mutation, API, E2E, a11y, security, perf) / all confirmed defects × 100 % | issue field "Found by" (defect template) | reported (evidence for the risk-based approach) | Of 36 DEFs: **API 16 (44.4 %)**, usability/a11y 10 (27.8 %), E2E 8 (22.2 %), security 7 + recovery 1 = 8 (22.2 %), unit white-box 5 (13.9 %), environment set-up 1 (2.8 %), static analysis 0, mutation 0, k6 0. The shares add up to more than 100 % because 9 DEFs were found by 2–3 areas; 27 were found by one area only ([defect-log.md §3.3](../defects/defect-log.md)). Mutation found test weaknesses instead: the 15 killable baseline survivors led to 10 new tests (UT-MK-01…10), and the one survivor created by operator v2 led to UT-MK-11 |
| Q4.3 | M4.5 Defect arrival and closure | new, closed and open per session (S3, S4, S5, F2) | issue timestamps | reported | Per checkpoint (the planned sessions did not apply): start → CP-1: 1 new (DEF-06); CP-1 → CP-2: 35 new (from 47 area records); CP-2 → CP-3: 0 new, 1 closed (DEF-01, 16:08). Open at CP-3: 35. The area records have no timestamps and the issues are filed after CP-3, so arrival is taken from when each area agent ran |

## 3. Counting rules

### 3.1 What counts as a defect (N_def)

* **Counted:** issues with label `type:defect`. This includes open, deferred and fixed issues,
  because density measures defects *found*.
* **Excluded:** resolutions `not-a-defect` and `duplicate`; category `cat:environment` (ENV-01 is
  reported separately as an environment defect); `type:test-defect` (faults in our own tests).
* **Attributed to in-scope code** when the issue's "Location" field names a file in the in-scope
  set (§3.2). Defects in other files (e.g. `app.php` for A-03) appear in the module total with a
  note, and are not counted against a single in-scope file.
* One root cause gives one defect, even if several tests fail because of it.

Read-only commands for extraction:

```bash
gh issue list --state all --label type:defect --limit 500 --json number,state,labels,title,createdAt,closedAt
gh api repos/{owner}/{repo}/issues/{number}/timeline --paginate --jq '.[] | select(.event=="reopened" or .event=="closed")'
```

### 3.2 How KLOC is counted

* **Measure:** SonarQube `ncloc` (non-comment, non-blank lines of code) on the **baseline commit
  `146f73a`**, taken from the Sonar baseline workflow (`sonar-baseline.yml`, manual dispatch) so
  that our fixes do not change the denominator. KLOC = Σ ncloc of the in-scope files / 1000.
* **In-scope file set:** `services/StockService.php`, `controllers/Api/StockApiController.php`,
  `controllers/StockController.php`, `views/purchase.blade.php`, `views/consume.blade.php`,
  `views/stockjournal.blade.php`, `public/viewjs/purchase.js`, `public/viewjs/consume.js`,
  `public/viewjs/stockjournal.js`.
* **Blade templates.** If Sonar does not report `ncloc` for a `.blade.php` file, the density is
  given (a) without the templates (PHP + JS only) and (b) with the templates counted by the same
  rule (non-blank, non-comment lines, e.g. `cloc --force-lang=PHP`). Both values are reported,
  with the rule used.
* **Reference size** (physical lines from `wc -l`, working tree at plan time, 2026-11-29, *not*
  KLOC): StockService.php 1,872; StockApiController.php 956; StockController.php 648;
  purchase.blade.php 191; consume.blade.php 153; stockjournal.blade.php 308; purchase.js 795;
  consume.js 797; stockjournal.js 149; **total 5,869**. NCLOC will be lower.

| Size value | Value |
|---|---|
| ncloc, PHP + JS in-scope files (baseline) | **`services/StockService.php`: 1,585** (Sonar baseline, [sonar-report.md](../evidence/area1/sonar-baseline/sonar-report.md)). The other 8 in-scope files: **not measured**, because the baseline report exports ncloc only for the whole project (26,286) and for `StockService.php` |
| ncloc incl. Blade templates (rule used) | **Not measured.** Sonar does not report the `.blade.php` files and `cloc` was not run. The physical lines from `wc -l` (5,869 for the 9 files) are not KLOC; for reference only: 20 defects / 5.869 k physical lines = 3.41 per 1,000 physical lines |
| KLOC used for M1.3 | **1.585 KLOC** (`services/StockService.php`, the file that holds the business-rule code). **Attribution rule:** a DEF counts against the file of the first `file:line` in its root-cause column in [defect-log.md](../defects/defect-log.md). By that rule StockService.php has 10 defects, StockApiController.php 5, StockController.php 1, purchase.blade.php 1, purchase.js 2, consume.js 1 (20 in the in-scope set), and 15 are in shared files outside the set (app.php, ExceptionController, BaseApiController, routes.php, auth middleware, layout and components, grocy.js, CSS). DEF-06 (environment) is excluded per §3.1 |

### 3.3 Test counts

* A **test** is one test case as reported in JUnit XML: one PHPUnit test method × one data-set
  row, one pytest parametrised case, one Playwright test. k6 and ZAP runs are *checks*. They feed
  G3, not the pass rate.
* Tests in the `known-defect` group are counted in the pass rate as *failed* if they expose an
  open defect. They are only excluded from the mutation run (EC-2 note).

## 4. Metric snapshot table (copied into every progress report)

The project ran in one session, so the planned reports #1/#2 became one progress report with three checkpoints
([progress-report.md](progress-report.md)). The columns below are the checkpoints at which values existed.

| Metric | Target | CP-2 15:45 (area final runs, before the fix) | CP-3 16:10 (after the DEF-01 fix) | Final (F2, submission commit) |
|---|---|---|---|---|
| M1.1 Requirements coverage | 100 % | 100 % (15/15) | 100 % (15/15) | not measured yet: F2 runs after the teammates' commits |
| M1.3 Defect density (defects/KLOC) | — | 6.31 (10 / 1.585, StockService.php) | 6.31 | not measured yet (F2) |
| M1.4 Test pass rate (overall) | reported | 80.6 % (437/542) | 81.4 % (443/544) | not measured yet (F2) |
| M2.1 / M2.2 Statement / branch coverage BRC | 100 % / 100 % | 100 % / 100 % | 100 % / 100 % | not measured yet (F2) |
| M2.4 MSI (BRC) | ≥ 80 % | 97.06 % local, 97.35 % CI | 97.17 % | not measured yet (F2) |
| M3.1 Access-matrix conformance | 100 % | 95 % (19/20) | 95 % (not re-run) | not measured yet (F2) |
| M3.3 / M3.4 p95 / failures | ≤ 1000 ms / < 1 % | 320.0 ms (worst 5-VU run) / 0.0 % | same (not re-run) | not measured yet (F2) |
| M3.6 Serious + critical axe violations | 0 | `/consume` 6 rules → 0 | same | not measured yet (F2) |
| M4.1 Reopen rate | < 10 % | not defined (0 closed) | 0 % (0/1) | not measured yet (F2) |

## 5. Change log

| Version | Date | Change | By |
|---|---|---|---|
| 1.0 | 2026-11-29 | Goals G1–G4, questions, metric formulas, data sources and counting rules | Test management (shared) |
| 1.1 | 2026-11-29, after CP-3 | Values filled from the area final runs, the after-fix re-runs and CI runs 46254966341 / 46255745215. KLOC basis and attribution rule recorded (§3.2). Snapshot table re-labelled to checkpoints CP-2/CP-3, because the planned report sessions did not occur. M2.3 counted from mcdc.md | Coordinator (AI agent for M1 23I-0053) |
