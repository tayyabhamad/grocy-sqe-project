# GQM — Goals, Questions, Metrics

| Item | Value |
|---|---|
| Version | 1.0 — 2026-11-29 (definitions only; all values are placeholders) |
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
| Q1.1 How many requirements are shown to work? | **M1.1 Requirements coverage** | RC = \|{ r ∈ R : ∃ test t traced to r with verdict *pass* in the final run }\| / \|R\| × 100 %, where R = {FR-01…FR-11, BR-01…BR-04}, \|R\| = 15 | Traceability tags in test names/markers/groups (test-plan §4.5) joined with the final run's JUnit XML | 100 % (EC-7) | «TBD: from final run» % (n = «TBD» /15) |
| Q1.1 | **M1.2 Fully passing requirements** (guards against masking by M1.1) | \|{ r ∈ R : every executed test traced to r passes }\| / \|R\| × 100 % | same | reported, no target | «TBD: from final run» %; failing: «TBD: list» |
| Q1.1 | M1.2b Untested requirements | \|{ r ∈ R : no executed test traced to r }\| | same | 0 | «TBD» |
| Q1.2 How many defects does the in-scope code hold relative to its size? | **M1.3 Defect density** | DD = N_def / KLOC (see §3 for N_def and KLOC). Also reported per file: DD_service (StockService.php) and DD_api (StockApiController.php) | GitHub Issues (§3.1) + SonarQube `ncloc` (§3.2) | reported (no target; compared between files and techniques) | «TBD: from final run» defects/KLOC |
| Q1.3 How much of the executed suite passes? | **M1.4 Test pass rate** | PR = passed / (passed + failed + errored) × 100 %, per suite and overall. Skipped and blocked are reported separately and are not in the denominator. Flaky tests (pass only on retry) count as failed | JUnit XML of each suite in the measured run (retries = 0) | reported per suite | unit «TBD», API «TBD», E2E «TBD», NF «TBD», overall «TBD» % |
| Q1.3 | M1.5 Execution progress | executed / planned test cases × 100 % | JUnit XML vs the planned counts in the progress report | 100 % for VH/H risks (EX-1) | «TBD» % |

### G2 — Strength of the white-box suite

| Question | Metric | Formula | Data source | Target | Value |
|---|---|---|---|---|---|
| Q2.1 How much of the business-rule code runs under test? | **M2.1 Statement coverage** | executed executable lines in the BRC / executable lines in the BRC × 100 % | PHPUnit Clover/HTML report (Xdebug coverage mode), restricted to the BRC line ranges | 100 % (EC-1a) | «TBD: from final run» % |
| Q2.1 | **M2.2 Branch coverage** | covered branches / total branches in the BRC × 100 % (Xdebug branch/path analysis) | PHPUnit report with path coverage on | 100 % (EC-1a) | «TBD: from final run» % |
| Q2.1 | M2.3 MC/DC coverage | independence pairs shown / conditions needing a pair, summed over the BRC decisions (e.g. L157: 4 conditions ⇒ 4 pairs, 5 tests) | Area 1 MC/DC tables, each row linked to a passing test | 100 % | «TBD» % |
| Q2.2 How many injected faults does the suite detect? | **M2.4 Mutation Score Indicator (MSI)** | MSI = (killed + timed-out + errored) / (all generated mutants − skipped/ignored) × 100 %, as reported by Infection (`stats.msi` in the JSON log) | Infection 0.35 JSON/HTML log, mutants filtered to BRC lines | ≥ 80 % (EC-2) | «TBD: from final run» % |
| Q2.2 | M2.5 Covered-code MSI | defeated mutants / mutants on covered lines × 100 % (`stats.coveredCodeMsi`) | same | reported | «TBD» % |
| Q2.2 | M2.6 Escaped mutants on BR-01 limit lines | count of escaped, non-equivalent mutants on L120, L372, L418 | same | 0 (EC-2) | «TBD» |
| Q2.2 | M2.7 Custom-mutator kill ratio | killed / generated, per custom mutator | same | reported | «TBD» / «TBD» |

### G3 — Non-functional quality

| Question | Metric | Formula | Data source | Target | Value |
|---|---|---|---|---|---|
| Q3.1 Is access control enforced? | **M3.1 Access-matrix conformance** | cells with observed = expected decision / 40 × 100 %; plus the count of unexpected allows | Playwright access-matrix report | 100 %, 0 (EC-5) | «TBD» %, «TBD» |
| Q3.2 Do error responses leak internals? | M3.2 Disclosure count | number of error responses containing `error_details` / `stack_trace` / `file` / an absolute path | pytest negative corpus + ZAP passive report | 0 (EC-6) | «TBD» |
| Q3.3 Is the system responsive under 5 users? | **M3.3 p95 latency** and **M3.4 unexpected failure rate** | p95 of `http_req_duration` (W1/W2); `http_req_failed` rate | k6 `--summary-export` JSON | ≤ 1000 ms; < 1 % (EC-3) | «TBD» ms; «TBD» % |
| Q3.4 Does it recover consistently after a crash? | M3.5 Recovery time and invariant violations | seconds from kill to the first 200 on `/api/system/info`; products violating the reconciliation invariant | recovery script log + SQL | ≤ 60 s; 0 (EC-9) | «TBD» s; «TBD» |
| Q3.5 Are the forms accessible? | **M3.6 Serious/critical axe violations** | count of axe violations with impact ∈ {critical, serious} on the fixed screen (3 states) | axe JSON; Lighthouse accessibility score as a supporting value | 0 (EC-4); Lighthouse ≥ 90 | before «TBD» → after «TBD»; Lighthouse «TBD» |
| Q3.6 Are dependencies safe? | M3.7 Untriaged critical/high advisories | count from `composer audit` + `yarn audit` without a triage decision | audit JSON + triage table | 0 (EC-8) | «TBD» |

### G4 — Process control

| Question | Metric | Formula | Data source | Target | Value |
|---|---|---|---|---|---|
| Q4.1 Do fixes hold? | **M4.1 Reopen rate** | RR = number of defects reopened at least once / number of defects closed as *fixed* at least once × 100 % (both counted over the whole project) | GitHub issue timeline: `reopened` events or the `status:reopened` label (§3.1) | reported; < 10 % desired | «TBD» % («TBD»/«TBD») |
| Q4.2 Are we on plan? | M4.2 Effort variance | (actual − E) / E × 100 % per area | [estimation.md](estimation.md) §4–5 | within E ± 2 SD | «TBD» |
| Q4.2 | M4.3 Schedule adherence | control points met on time / 4 | progress reports | 4/4 | «TBD» |
| Q4.3 Which techniques find the defects? | M4.4 Defects per technique / level | confirmed defects found by each level (static, unit, mutation, API, E2E, a11y, security, perf) / all confirmed defects × 100 % | issue field "Found by" (defect template) | reported (evidence for the risk-based approach) | «TBD» |
| Q4.3 | M4.5 Defect arrival and closure | new, closed and open per session (S3, S4, S5, F2) | issue timestamps | reported | «TBD» |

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
| ncloc, PHP + JS in-scope files (baseline) | «TBD: from Sonar baseline» |
| ncloc incl. Blade templates (rule used) | «TBD» |
| KLOC used for M1.3 | «TBD» |

### 3.3 Test counts

* A **test** is one test case as reported in JUnit XML: one PHPUnit test method × one data-set
  row, one pytest parametrised case, one Playwright test. k6 and ZAP runs are *checks*. They feed
  G3, not the pass rate.
* Tests in the `known-defect` group are counted in the pass rate as *failed* if they expose an
  open defect. They are only excluded from the mutation run (EC-2 note).

## 4. Metric snapshot table (copied into every progress report)

| Metric | Target | PR #1 (CP3) | PR #2 (end of day) | Final (F2) |
|---|---|---|---|---|
| M1.1 Requirements coverage | 100 % | «TBD» | «TBD» | «TBD: from final run» |
| M1.3 Defect density (defects/KLOC) | — | «TBD» | «TBD» | «TBD: from final run» |
| M1.4 Test pass rate (overall) | reported | «TBD» | «TBD» | «TBD: from final run» |
| M2.1 / M2.2 Statement / branch coverage BRC | 100 % / 100 % | «TBD» | «TBD» | «TBD: from final run» |
| M2.4 MSI (BRC) | ≥ 80 % | «TBD» | «TBD» | «TBD: from final run» |
| M3.1 Access-matrix conformance | 100 % | «TBD» | «TBD» | «TBD: from final run» |
| M3.3 / M3.4 p95 / failures | ≤ 1000 ms / < 1 % | «TBD» | «TBD» | «TBD: from final run» |
| M3.6 Serious + critical axe violations | 0 | «TBD» | «TBD» | «TBD: from final run» |
| M4.1 Reopen rate | < 10 % | «TBD» | «TBD» | «TBD: from final run» |

## 5. Change log

| Version | Date | Change | By |
|---|---|---|---|
| 1.0 | 2026-11-29 | Goals G1–G4, questions, metric formulas, data sources and counting rules | Test management (shared) |
| «TBD» | «TBD» | Values filled | Coordinator |
