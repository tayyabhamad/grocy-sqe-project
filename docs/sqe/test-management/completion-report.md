# SQE-TCR-01 — Test completion report: Grocy 4.7.1 stock module (W1 Purchase / W2 Consume)

| Item | Value |
|---|---|
| Report identifier | SQE-TCR-01, version 1.0 (draft) — 2026-11-29, written after CP-3 (16:10) |
| Test plan | [SQE-TP-01](test-plan.md) v1.1 (the v1.0 targets are unchanged; the change log records what changed during execution) |
| System under test | Grocy 4.7.1, baseline `146f73a` (imported as `fe207d6`); module Stock: `StockService`, `StockApiController`, `StockController`, purchase/consume/journal views and scripts |
| Test basis | [00-test-basis.md](../00-test-basis.md): W1, W2, undo; FR-01…FR-11, BR-01…BR-04; roles manager/clerk; assumptions A-01…A-03 |
| Period | Working day 2026-11-29, 13:45–16:10. The follow-up (F1 commits, F2 final run on the submission commit, F3 viva preparation) has not started |
| Prepared by | Coordinator: the AI coding agent (Claude Code) working for Member 1, 23I-0053 ([ai-use-record.md](../ai-use-record.md)). Review and sign-off by 23I-0053, 24P-3039 and 24I-3061 are pending (§13) |
| Evidence | `docs/sqe/evidence/` and the GitHub Actions runs named in the text. Numbers are copied from those files and runs; where a value was not measured, the reason is given |

## 1. Summary

> **Recommendation: HOLD — do not release (No-go).**
> An S1 data-integrity defect is open. DEF-02: undoing one purchase deletes the merged stock of another,
> identical purchase. Under [exit-criteria.md §5](exit-criteria.md#5-release-decision-rule), any open S1 is a
> No-go on its own, and a conditional go is not allowed while it is open. In addition:
> * **RC-1 is not met**: 5 open S1/S2 defects on BR-01/BR-04;
> * **RC-3 is not met**: 19/20 access decisions, and only 20 of the 40 planned cells;
> * **RC-2 is met** for p95 and the failure rate.

* **What was tested.** W1 purchase, W2 consume and undo, which share one record (the product's `stock` rows and
  `stock_log` bookings). The levels: static analysis, white-box unit tests with path coverage, mutation testing,
  API/integration tests with generated EP/BVA data, six Playwright use cases, usability and accessibility,
  defensive security, load, and failure-and-recovery. The suites ran on isolated, reset instances, plus a CI
  quality gate on GitHub Actions.
* **Headline results.**
  - Requirements: 15/15 have at least one passing test, but only 1/15 (BR-02) passes all its tests.
  - White-box: the business-rule code has 100 % line and 100 % branch coverage, and the MSI is 97.17 %.
  - Pass counts: API 279/365, E2E 36/41, unit 121 plus 4 known-defect tests.
  - **0 unexpected failures in any suite.** Every non-passing test or check is a strict expected-fail or a recorded check that documents a
    logged defect.
* **Defects.** 36 unique (2 S1, 11 S2, 15 S3, 8 S4) from 48 source records. 1 closed (DEF-01, fixed through
  [PR #2](https://github.com/tayyabhamad/grocy-sqe-project/pull/2)), 35 open, 0 reopened.
* **What holds.**
  - The amount limits (0 and the stock).
  - The default-due-date rule BR-02, which passed exhaustively.
  - The server-side permission check on every state-changing call that was tested.
  - Response times well inside the limits.
  - No critical or high dependency advisory.
* **What does not hold.** Mainly the **consistency of the shared record**: undo after compaction (DEF-02), consume
  from a selected entry (DEF-03), tare weigh-in above the gross (DEF-04), duplicates on retry (DEF-07) and
  non-atomic bookings (DEF-08). Next are **stack traces and paths in API errors** (DEF-05) and **accessibility**
  outside the one fixed screen.
* **How it was done.** An AI agent ran six area agents in parallel. The working day took 2 h 25 min, with about
  20 min of decisions by Member 1. The plan was committed after the area work had started, so several planned
  measurements were done differently (§4). The Area 2 work, the Area 3 work and four of the six use cases are not
  yet committed by their owners.

## 2. Test object, environment and evidence

| Item | Value |
|---|---|
| Local execution | Windows 11 Pro 10.0.26300, PHP 8.5.13 NTS, SQLite 3.53.4 (the bundled 3.54.1 breaks migration 0210, ENV-01/DEF-06), PHP built-in server (single process), one instance per suite (ports 18080–18085), golden-DB reset before every test or run |
| CI | GitHub Actions `ubuntu-24.04`. `ci.yml` (unit + coverage → SonarQube gate; mutation; gated deploy), `e2e.yml`, `sonar-baseline.yml`. Full gate green on `main` in run 46254966341 (`5af2a62`); post-merge run 46255745215 (`4640da8`). `area2-api.yml` and `area3-quality.yml` exist only in the working tree (not committed) |
| Tools | PHPUnit 13.4, Xdebug 3.5.3, Infection 0.35.13 (+4 custom operators), SonarQube Community 26.11, pytest, Playwright 1.65.1 (Chromium), @axe-core/playwright 4.14.1, Lighthouse 13.6.0, OWASP ZAP 2.17.0 (passive), Composer/yarn audit + OSV.dev, k6 2.4.0 |
| Product code | Area runs: baseline. After-fix re-runs: `186e453` / `4640da8` (DEF-01 fix: a 13-line change in `UndoBooking`). The `/consume` accessibility fix is an **uncommitted** change to `views/consume.blade.php` |

## 3. What was tested and what was not

### 3.1 Tested

| Feature / characteristic | Requirements, risks | Levels and techniques | Evidence |
|---|---|---|---|
| Purchase incl. default due date and tare weight | FR-01…FR-04, BR-01…BR-03; PR-01/02/03/08 | Unit (MCC/MC-DC, BVA, decision tables, 100 % branch), mutation, API (EP/BVA generator, BR-02 decision table with 36 + 2 rows, BR-03 table), E2E UC-01 and UC-05 | [unit-tests.md](../area1/unit-tests.md), [api-testing.md](../area2/api-testing.md), [automation.md](../usecases/automation.md) |
| Consume incl. FIFO, location, entry, spoiled, tare | FR-05…FR-08, BR-01, BR-03; PR-01/03/05/13 | Unit, mutation (incl. the custom location and tare operators), API (dynamic maximum = stock, entry and location classes), E2E UC-03, UC-04, UC-05 | same |
| Undo of a booking or transaction | FR-09, BR-04; PR-04 | State-transition tables (unit, API), 1-switch sequences, MC/DC of the guards, custom operators on the SQL guards, cross-workflow A-02 sequence, E2E UC-02, the fix through PR #2 | [mutation.md](../area1/mutation.md), [rca.md](../defects/rca.md) |
| Permissions | FR-10; PR-06/07 | API auth/role matrix (C8 24/24, C9 16/16), access matrix (20 decisions), E2E UC-06, security-control checks SC-01…SC-10 | [api-coverage.md](../area2/api-coverage.md), [security.md](../area3/security.md) |
| Reading the shared record | FR-11; PR-15 | Read back before and after every API and E2E step (oracle); k6 load on `GET /api/stock/products/1` | [traceability.md](traceability.md) |
| Static quality | — | SonarQube baseline and gate; complexity per function, checked against the hand-built CFG (UndoBooking 22 = 22) | [static-analysis.md](../area1/static-analysis.md), [cyclomatic.md](../area1/cyclomatic.md) |
| Usability, accessibility | PR-10 | 8 task and keyboard tests, axe + Lighthouse on 5 screens before/after, fix and re-test of `/consume` | [usability.md](../area3/usability.md) |
| Security (defensive) | PR-06/07/12 | Access matrix, ZAP passive scan of real W1/W2 traffic (843 messages), source and configuration review, dependency audit (114 PHP + 48 front-end packages) | [security.md](../area3/security.md) |
| Performance, recoverability | PR-09/11 | k6 at 1 and 5 VUs (4 runs + 1 diagnostic); storage-fault injection and lock test for W1/W2 | [performance.md](../area3/performance.md) |

### 3.2 Not tested (with reasons)

| Item | In the plan? | Reason | Consequence |
|---|---|---|---|
| By-barcode add/consume routes (`StockApiController` L162, L328) | yes (10 endpoints, EC-5 rows 5 and 7) | Area 2's verified contract has 8 endpoints; the area design did not take this detail from the plan (§4) | PR-06 stays at L 2: the permission checks of these routes were not exercised |
| 20 of the 40 access-matrix cells, incl. the forged-session-cookie subject | yes (EC-5) | Area 3 built a 20-decision matrix over 3 subjects. API invalid-key and undo-transaction cells are covered by Area 2 (C8, C9) | RC-3 cannot reach 100 % of the planned cells |
| Process kill during a write burst, recovery time (EC-9a) | yes | Area 3 used a storage-fault double (SQLite trigger) and a 2 s lock instead | EC-9(a) not measured; the defect DEF-08 was found anyway |
| Load on the write mix add → consume → GET, 3 min steady state, invariant after load (EC-3c) | yes | Area 3 chose the read used by both screens, so that runs were repeatable from identical data | RC-2 (c) not measured; the write path under load is not covered |
| axe in the validation-error and success states | yes (EC-4) | The initial and the "product picked" states were audited instead | EC-4 is judged on 2 of 3 states |
| UC-01 double submit (PR-08, UI) | yes | Not automated in UC-01. The API duplicate was tested (DEF-07) | UI duplicate behaviour not shown |
| Concurrent-consume race (PR-11) | no (§3.2 of the plan) | The single-process built-in server cannot produce it | Residual risk, no claim |
| Screen-reader test, user study | no | Not in the time box; automated tools find only part of the WCAG problems | Residual risk for screen-reader users |
| OWASP Dependency-Check | optional | The NVD download takes hours; Composer/yarn audit and OSV.dev were used | 2 VCS-fork packages could not be matched |
| Active security testing, other browsers, other locales, production server | no (§3.2 of the plan) | Out of scope by design | No claims for these |
| Final run on the submission commit (F2), and CI runs of the Area 2/3 suites and UC-03…UC-06 | yes (F2) | That work is not yet committed by its owners (F1) | All Area 2/3 and UC-03…06 results are local runs |
| SC-10 re-run after the DEF-01 merge | proposed in the defect log | Not recorded in the evidence | DEF-02 is open on the pre-fix SC-10 result and on code reading of the fix |

## 4. Deviations from the plan

The plan (commit `9fe4bab`, 14:53) was written in parallel with the area work, which started at ≈ 14:45. The
area designs therefore did not take the plan's measurement details. **No target was changed.** Each criterion is
judged against its v1.0 target, and where an area used its own, looser limit, the stricter plan target is used.

| Plan said | Executed | Effect on the evaluation |
|---|---|---|
| Hour-level schedule S0–S5, control points CP1–CP4 (T0 + 1:30 … + 5:15) | Done at T0 + 2:25. Three checkpoints were held instead: CP-1 14:45, CP-2 15:45, CP-3 16:10 ([progress-report.md](progress-report.md)) | No de-scope step was needed. EN-1 was met late (the risk register was committed after execution started) |
| Members do the work; the coordinator consolidates | An AI agent did the work and the consolidation; Member 1 spent ≈ 20 min on decisions | The knowledge-transfer risk PJ-04 rises to Very high; F3 becomes essential |
| EC-3: add → consume → GET, 30 s + 3 min at 5 VUs, p95 ≤ 1000 ms | `GET /api/stock/products/1`, 10 s + 60 s at 1 and 5 VUs, Area 3's own limits ≤ 500 / ≤ 1500 ms | RC-2 judged at ≤ 1000 ms: met for p95 and failures; the invariant was not measured |
| EC-5: 4 subjects × 10 actions = 40 cells | 20 decisions, 3 subjects; plus Area 2's API auth/role coverage | RC-3 not met (19/20; matrix incomplete) |
| EC-9: kill the server during writes | Storage-fault injection + transient lock | (a) not measured; (b) measured (violated) |
| EC-4: 3 axe states | 2 states (initial, product picked) | Met for the audited states |
| 2 custom mutators, MSI ≥ 80 % | 4 custom operators; CI gate MSI ≥ 97 % | Stronger than planned |
| Lighthouse on one screen (de-scope step 1 allowed) | All five screens, before and after | Stronger than planned |
| Fix the P1 defects in S4 | DEF-01 fixed (PR #2). DEF-02…DEF-05 (P1, fix-now) not fixed and not yet formally deferred | EX-3 not met; a decision is needed (§10) |
| Each member commits their own area | Area 1, UC-01/02 and the test-management documents are committed; Area 2, Area 3, UC-03…06 and the `/consume` fix are not | PJ-02 still High; CI does not yet run those suites |

## 5. Results per level

| Level | Executed | Result | Key numbers | Criterion |
|---|---|---|---|---|
| Static (SonarQube 26.11) | Baseline + gate on every push/PR | Gate passed on `main` (run 46254966341) | Baseline: ncloc 26,286; complexity 4,467; cognitive 4,378; duplication 13.6 %; bugs 15, vulnerabilities 3, code smells 31, debt 98 min; ratings maintainability A / reliability E / security C (all bugs and vulnerabilities outside `StockService.php`, which has 0 issues). Complexity: AddProduct 29, ConsumeProduct 24, UndoBooking 22 (hand CFG 22). Gate: bugs > 15, vulnerabilities > 3, security worse than C, maintainability worse than A, duplication > 14 %, coverage < 60 % → fail | — |
| Unit / white-box (PHPUnit 13, Xdebug) | 121 + 4 known-defect tests | 121 pass, 4 expected-fail (D-A1-02…05) | 100 % line and branch in every in-scope method (AddProduct 100 % of its in-scope lines; raw 86.44 % branches, label printer justified); whole `StockService.php` 61.1 % lines (CI) | EC-1a **met** |
| Mutation (Infection 0.35) | 353 mutants after the fix | MSI **97.17 %**, 10 survivors, all equivalent | Baseline 92.94 % (24 survivors: 9 equivalent, 6 missing test, 9 weak assertion → 10 new tests UT-MK-01…10; UT-MK-11 added for the operator-v2 survivor); final before the fix 97.06 % local / 97.35 % CI (340 mutants) | EC-2 **met** |
| CI quality gate | `ci.yml`, branch protection | Demonstrated | Blocked [PR #1](https://github.com/tayyabhamad/grocy-sqe-project/pull/1): an untested 1000-unit consume limit regressed 4 BR-03 tare-weight tests, so `unit-tests` failed and `mutation` refused to run; merge blocked (run 46255317192). [PR #2](https://github.com/tayyabhamad/grocy-sqe-project/pull/2): red run 46255357440 after the regression test, green runs 46255454680 (gate) and 46255454682 (E2E) after the fix; merged 16:08 | — |
| API / integration (pytest) | 365 tests: 247 generated-case tests (incl. a data-freshness check), 99 hand-written, 19 generator unit tests | 279 pass, 86 strict xfail, 0 fail | Before the fix 277 + 88 (16 defects). Coverage: endpoints, methods, input classes, BVA points, omissions, content types, auth and role 100 %; documented status codes 26/28 (no seeded role lacks `STOCK_PURCHASE`; 400 on GET entries never occurs, DEF-35). Regeneration demo: 2 constraints changed → 5 new failures and 3 new passes, as predicted | — |
| E2E use cases (Playwright) | 41 tests: 6 main, 15 alternative, 17 exception flows, 3 defect checks | 36 pass, 5 expected-fail | Before the fix 35 + 6. UC-02-EXC3 passes after PR #2. Green on GitHub Actions for the committed specs (UC-01/02) | — |
| Usability / accessibility | 8 tests; 5 screens audited before/after | 4 pass, 4 expected-fail (UX defects) | Keyboard order on `/purchase` correct in both directions. 16 merged issues (9 both tools, 4 axe only, 3 Lighthouse only). `/consume`: Lighthouse 54 → 100, axe 11 rules / 44 nodes → 0 (critical + serious 6 → 0). `/purchase` 64, `/stockjournal` 70, `/stockoverview` 70 unchanged | EC-4 **met** (2 of 3 states) |
| Security | 20 access decisions, 10 control checks, ZAP passive, dependency audit | 19/20 decisions; 4/10 controls | Decisions: 9 allowed, 11 denied. Mismatch: AC-12, the clerk can open `/consume`; the submit is still 403 and stock is unchanged. ZAP: 843 messages, 184 alerts in 10 types: 0 High, 4 Medium, 2 Low, 4 Info. Composer 114 packages, 0 advisories; yarn 48 packages, 1 moderate (moment 2.30.1, CVE-2026-17495 → 2.31.0, not reachable) | EC-5 **not met**, EC-6 **not met**, EC-8 **met** |
| Performance (k6 2.4.0, attempt 3) | R1–R4 + 1 diagnostic | All 4 PASS, 0 unexpected failures | R1 1 VU p95 13.2 ms, 81.9 req/s; R2 1 VU 13.3 ms, 81.6 req/s; R3 5 VUs 59.1 ms, 88.9 req/s; R4 5 VUs 320.0 ms, 25.3 req/s. 5 VUs are bimodal; port exhaustion tested and rejected (diagnostic 31.1 req/s, p95 209.8 ms) | EC-3 **(a)(b) met**, (c) not measured |
| Recovery (pytest + fault injection) | 5 tests | 3 pass, 2 strict xfail | A failed write leaves an orphan booking and the retry duplicates it (W1 and W2); a 2 s lock is absorbed in 2.14 s | EC-9 **not met** |

## 6. Defects

### 6.1 Counts

| | S1 | S2 | S3 | S4 | Total |
|---|---|---|---|---|---|
| Found (unique) | 2 | 11 | 15 | 8 | **36** |
| Closed (fixed, verified) | 1 | 0 | 0 | 0 | 1 |
| **Open** | **1** | **11** | **15** | **8** | **35** |
| of which triage fix-now (P1), not fixed | 1 (DEF-02) | 4 (DEF-03, -04, -05; DEF-06 contained by the workaround) | — | — | 5 |
| of which deferred | — | 7 (DEF-07…-13) | 15 (DEF-14…-28) | 7 | 29 |
| of which won't fix | — | — | — | 1 (DEF-31) | 1 |
| Reopened | 0 | 0 | 0 | 0 | 0 |

Source and full table: [defect-log.md](../defects/defect-log.md). The GitHub issue numbers are filled in there by
the coordinator. Note: `defects.json` still shows DEF-01 as `in-progress`; the log is authoritative.

### 6.2 The most important open defects

| DEF | Sev / Prio | Defect | Evidence | Workaround until fixed |
|---|---|---|---|---|
| **DEF-02** | **S1 / P1** | Undoing one purchase deletes the stock of another identical purchase (merged by `CompactStockEntries`). Stock and journal disagree silently | SC-10: clerk buys 1, manager buys 1 identical, manager undoes only his booking → stock 4 → 6 → **4**, the clerk's booking is still active | Do not undo a purchase while another purchase of the same product with the same price, due date and location exists; correct with an inventory correction |
| DEF-03 | S2 / P1 | Consume from a specific entry is checked against the product total; less than requested is consumed and success is reported | UT-KD-02, API-RR-13, UC-04-EXC2 ("Removed 3 Pieces", booking −2) | Never request more than the selected entry holds; check the booking |
| DEF-04 | S2 / P1 | Tare-weight consume with a gross weight above tare + stock still consumes | UT-KD-04, API-DT-BR03-C4 (gross 1300 consumes 100) | Never weigh in above the current gross weight |
| DEF-05 | S2 / P1 | API errors disclose stack traces, absolute paths and raw SQL errors | ≥ 22 of 95 generated error responses; SC-03 (403 with a 27-frame trace) | None in the application: expose the API only on a trusted network |
| DEF-08 | S2 / P2 | Bookings are not atomic: a storage failure leaves an orphan booking, and the retry duplicates it | Recovery tests, 2 strict xfail; RCA-02 | After a 400 containing `SQLSTATE`, reconcile before retrying. A W1 orphan can be undone |
| DEF-07 | S2 / P2 | An identical request sent twice books twice (no idempotency) | API-DUP-01/02 | Check the journal after a retry and undo the duplicate |
| DEF-06 | S2 / P1 | SQLite 3.54.1 in PHP 8.5.13 for Windows breaks migration 0210 (ENV-01) | Set-up | Swap in SQLite 3.53.4 ([01-setup.md](../01-setup.md)) |
| DEF-09, -10, -11 | S2 / P2 | Amount field shrinks to 3 px when validated; fields and icon links without accessible names | T7, axe, Lighthouse | Fixed on `/consume` only (uncommitted) |
| DEF-12, -13 | S2 / P2 | Stock stored at a non-existent location when a due date is sent; wrong JSON types end in HTTP 500 | UT-KD-03, API-RR-07; 13 generated cases | Send only valid location ids and JSON types |

### 6.3 Closed: DEF-01 (A-02)

The undo of a purchase whose stock entry had been partly consumed was accepted. For example, purchase 10 →
consume 4 → undo the purchase gave stock 0 while the active journal summed to −4. Cause: the dependency predicate
at `StockService.php:1505` compares a nullable `correlation_id` with NULL, so plain consumes never count as
dependent (RCA-01).

The fix: for bookings that create the entry (a purchase or a positive inventory correction), count every later
active booking on the entry. Other types keep the upstream rule. A first, broader variant broke UT-MK-08, so the
fix was narrowed instead of the test being changed.

Verification:
* the regression test UT-BR04-25 was red in CI first (run 46255357440), then green after the fix;
* MC/DC of the new decision: UT-BR04-25/26/27;
* coverage stays 100 % / 100 %; MSI 97.17 % with one new equivalent survivor;
* API-ST-04, API-XW-03 and UC-02-EXC3 turned from strict expected-fail to pass.

The four-eyes confirmation by a member other than the fixer is pending (F1).

### 6.4 Where the defects are

By count, no category dominates. The vital few needed to pass 80 % are five categories: accessibility,
data-integrity, validation, usability, api-design. Weighted by severity, **data-integrity leads**: both S1s and
5 of the 13 major defects. The causes cluster in three places:
1. the bookkeeping in `StockService` (undo, compaction, limit checks, no transaction);
2. the API input and response handling;
3. the shared UI components.

All three RCAs (ENV-01, RCA-01, RCA-02) have the primary cause category **Method**: a missing check, test or
design rule. Full analysis: [pareto.md](../defects/pareto.md), [rca.md](../defects/rca.md).

## 7. Residual risk per risk ID

Scored on the scales of [risk-register.md §1](risk-register.md#1-scales-and-levels). The details and the
workaround for each risk are in the register's §4 (last column) and §6.

| ID | Risk | Planned (v1.0) | **After testing** | What remains | Needed before a release |
|---|---|---|---|---|---|
| PR-04 | Undo leaves stock and journal inconsistent | 25 VH | **25 VH** | DEF-02 (S1) open; DEF-01 fixed | Fix DEF-02 with a regression test; re-run SC-10, UC-02 and the API-XW sequences |
| PR-03 | Tare-weight miscalculation | 16 H | **20 VH** | DEF-04 (S2), DEF-15, DEF-34 | Fix DEF-04 (a local check), or an explicit deferral with the workaround |
| PR-05 | Wrong entries or amounts on a restricted consume | 16 H | **20 VH** | DEF-03 (S2) | Fix DEF-03, or an explicit deferral |
| PR-07 | Information disclosure in error responses | 15 H | **15 H** | DEF-05 (S2), DEF-29, DEF-36 | Apply the one-line `addErrorMiddleware` fix |
| PR-08 | Duplicate bookings on retry | 12 H | **15 H** | DEF-07 (deferred: needs an idempotency design); UI double submit untested | Accept the deferral with the workaround |
| PR-09 | Non-atomic writes on storage failure | 10 H | **15 H** | DEF-08 (deferred: design change); process kill not tested | Explicit team acceptance of the deferral (CAPA-03) |
| PR-10 | Usability / accessibility barriers | 9 M | **15 H** | 16 issues; `/purchase` 64, journal 70, overview 70; `/consume` fixed but uncommitted | Commit the `/consume` fix; move it into the shared components |
| PR-13 | Weak API input handling | 8 M | **15 H** | 8 defects incl. DEF-12, DEF-13 (S2) | Accept with workarounds, or one validation layer at the API boundary |
| PR-14 | SQLite incompatibility (ENV-01) | 12 H | **12 H** | Contained locally; no version guard (CAPA-01 preventive) | Build the guard, or document the pinned version for operators |
| PR-01 | Consume beyond stock / non-positive amounts | 10 H | **10 H** | Core limits hold; DEF-27 (S3) on the substitution path | — |
| PR-06 | Authorisation bypass | 10 H | **10 H** | No state-changing allow seen; by-barcode routes and the forged cookie untested; DEF-14 | Test the by-barcode routes (F1) |
| PR-11 | Performance under concurrent users | 9 M | **9 M** | Read path well within limits; write path and race untested; unexplained bimodal 5-VU mode | No capacity claim is made |
| PR-12 | Known-vulnerable dependencies | 9 M | **6 M** | moment 2.30.1 (moderate, not reachable) | Upgrade moment to ≥ 2.31.0 |
| PR-02 | Wrong default due date | 12 H | **4 L** | BR-02 passed exhaustively | — |
| PR-15 | Wrong values in read functions | 3 L | **3 L** | DEF-35 (S4) | — |
| PJ-01 | Time box | 16 H | **4 L** | Closed for the working day | — |
| PJ-02 | Teammates' commits | 16 H | **16 H** | Area 2/3 work, UC-03…06 and two workflows uncommitted | F1 commits from the owners' accounts |
| PJ-03 | Tool / CI instability | 12 H | **9 M** | 7 problems, all resolved | — |
| PJ-04 | Viva knowledge transfer | 12 H | **20 VH** | ≈ 20 min of human involvement so far | F3 walkthrough of every area |
| PJ-05 | Invalid results from shared state | 9 M | **6 M** | Controlled (reset, retries 0, 0 flaky) | — |
| PR-16 (proposed) | API error contract / robustness | — | 15 H (proposed) | DEF-24, DEF-26, DEF-36 | Team to agree on adding the risk |

After testing: 4 VH, 9 H, 4 M, 3 L, against 1 VH, 13 H, 5 M, 1 L at plan time. The highest product risks were
confirmed, not removed.

## 8. Exit criteria status

### 8.1 Release and supporting criteria (EC)

| ID | Target | Actual | Met? |
|---|---|---|---|
| EC-1a | 100 % statements and branches of the BRC | 100 % / 100 % | **Yes** |
| EC-1b | 0 open S1/S2 on BR-01/BR-04 | 5 (DEF-02, -03, -08, -09, -13) | **No** |
| EC-2 | MSI ≥ 80 %; 0 escaped on L120/L372/L418 | 97.17 %; 0 | **Yes** |
| EC-3 | p95 ≤ 1000 ms; < 1 %; invariant 100 % | 320.0 ms (worst); 0.0 %; not measured | **Partly** |
| EC-4 | 0 critical/serious axe violations on the fixed screen; Lighthouse ≥ 90 | `/consume` 6 → 0 rules; Lighthouse 100 (2 of 3 states) | **Yes** |
| EC-5 | 100 % match; 0 unexpected allows | 19/20 (20 of 40 cells); 1 page-render allow, 0 state-changing | **No** |
| EC-6 | 0 responses with internals | ≥ 22 of 95 | **No** |
| EC-7 | 15/15 requirements with a passing test | 15/15 | **Yes** |
| EC-8 | 0 untriaged critical/high advisories | 0 | **Yes** |
| EC-9 | recovery ≤ 60 s; 0 invariant violations | not measured; violated in 2/2 fault runs | **No** |

Details per criterion: [exit-criteria.md §2](exit-criteria.md#2-criteria).

### 8.2 Test-plan exit criteria (EX)

| ID | Criterion | Status | Met? |
|---|---|---|---|
| EX-1 | 100 % of the planned VH/H tests executed; Medium scans; Low smoke | Medium scans and Low smoke done. **VH/H gaps:** process-kill recovery (PR-09), by-barcode routes and the forged cookie (PR-06), UI double submit (PR-08) | **No** |
| EX-2 | EC-1…EC-5 evaluated with actual values | §8.1 | **Yes** |
| EX-3 | No open S1; every open S2 with triage decision, workaround and residual-risk entry | **DEF-02 (S1) open.** All S2s have a triage decision (defect log) and a residual-risk entry (register v1.1). DEF-05 has no in-app workaround | **No** |
| EX-4 | Requirements coverage measured; every FR/BR has an executed test; every failing test is linked to a defect | 15/15; every expected-fail test names its DEF ([traceability.md](traceability.md)) | **Yes** |
| EX-5 | Completion report, residual risk, change log | This report (draft); register v1.1; plan v1.1. Sign-off pending | **Yes** (draft) |

## 9. Release criteria — actual vs target

| RC | Criterion | Target | Actual | Met? |
|---|---|---|---|---|
| **RC-1** (EC-1) | Business-rule code fully covered, and no open S1/S2 defect in BR-01/BR-04 | 100 % statements + 100 % branches; **0** open S1/S2 on BR-01/BR-04 | 100 % + 100 % (121 tests, after the fix); **5 open**: DEF-02 (S1), DEF-03, DEF-08, DEF-09, DEF-13 (S2) | **No** |
| **RC-2** (EC-3) | p95 and failure rate of W1/W2 at 5 VUs | p95 **≤ 1000 ms**; failures **< 1 %**; invariant holds | p95 **320.0 ms** (worst run; 59.1 ms in the other); failures **0.0 %** (0 of 16,663); invariant **not measured** (read-only load) | **Yes for p95 and failures**; invariant not measured |
| **RC-3** (EC-5) | Every access-matrix decision as expected | **100 %** match; **0** unexpected allows | **95 %** (19/20); 20 of the 40 planned cells executed; 1 recorded allow (AC-12, page render, no state change) | **No** |

Note on RC-3. EC-5 judges browser rows by their effect ([exit-criteria.md §4](exit-criteria.md#4-access-matrix-actions-for-ec-5)).
Mapped onto the planned matrix, AC-11 and AC-12 together form the clerk's "open `/consume` and submit" cell, and
that cell is denied by effect. So no executed cell shows an unexpected state change. Two things still prevent
100 %: Area 3's matrix records AC-12 as a mismatch, and half of the planned cells were not run. RC-3 is therefore
reported as **not met**, not as met by reinterpretation.

## 10. Release-or-hold recommendation

**Recommendation: HOLD (No-go).** Do not release this build of the stock module for use with real stock data.

**Against the decision rule** ([exit-criteria.md §5](exit-criteria.md#5-release-decision-rule)):

| Rule | Condition | This build |
|---|---|---|
| Go | RC-1, RC-2, RC-3, EC-2, EC-4 met, and EX-1…EX-5 met | RC-1 ✗, RC-3 ✗, EX-1 ✗, EX-3 ✗; met: RC-2 (p95, failures), EC-2, EC-4 → **not Go** |
| Conditional go | A missed criterion is quantified and has a workaround, all three members accept the residual risk, and **no S1 is open** | DEF-02 (S1) is open → **not allowed** |
| No-go | Any open S1, or an unexpected allow in EC-5 | **DEF-02 is open → No-go** |

**Evidence for HOLD:**
1. **DEF-02 (S1) corrupts the shared record silently.** After two identical purchases, undoing one deletes both
   (SC-10: stock 4 → 6 → 4, the other booking still active). It is not an exotic case: identical purchases (same
   product, price, date, location) are common, and undo is a normal correction step.
2. **Four more data-integrity or reliability S2 defects** hit the same record: DEF-03, DEF-04, DEF-07, DEF-08.
   Each makes stock and journal disagree or misreport what was booked. Each has a workaround, but every one of
   them relies on users checking the journal by hand.
3. **API errors expose internals** (DEF-05, EC-6 not met). That matters for any deployment beyond one trusted
   machine.
4. **What was verified holds well** and does not change the decision: the amount limits, BR-02, the
   server-side permission checks on every write, the response times, and the dependencies. The test evidence is
   strong (0 unexpected failures; MSI 97 %), so the defects are real findings, not test noise.

**What would allow a re-evaluation (at F2):**
1. Fix DEF-02 (in `UndoBooking`, subtract the booking's amount from the merged row and refuse when it is
   insufficient, or stop merging rows of different bookings). Add a regression test "two identical purchases →
   undo one → stock = journal". Re-run SC-10, UC-02 and the API cross-workflow tests, with four-eyes verification.
2. Decide on the other P1s: DEF-03, DEF-04 and DEF-05 all have local fixes according to the defect log. Fix them,
   or defer them explicitly with their workarounds.
3. Accept the DEF-08 deferral explicitly (CAPA-03 containment), because it sits on the High risk PR-09.
4. Commit the Area 2 and Area 3 suites, UC-03…UC-06 and the `/consume` fix, so that CI covers them. Then run the
   final run on the submission commit.

With 1–4 done, a **conditional go** could be considered: the remaining S2s would need workarounds that all three
members accept. A **go** needs more: EC-1b = 0 (DEF-03, DEF-08, DEF-09 and DEF-13 fixed as well), and RC-3
demonstrated on the full matrix, with DEF-14 fixed or the missing cells run.

## 11. Effort, schedule and the use of AI

| Measure | Plan | Actual |
|---|---|---|
| Working-day effort | 17.08 ph (PERT E; capacity 15–18 ph) | 5.68 timed AI-agent wall-clock hours; 2.42 h elapsed (13:45–16:10); ≈ 0.33 human ph |
| Follow-up | 4.13 ph | not started |
| Schedule | 5–6 h window, CP4 at T0 + 5:15 | Day work done at T0 + 2:25; no de-scope |

The large variance comes mainly from a change of unit and method: an AI agent with six parallel sub-agents
replaced manual work. It does not mean the estimate was badly made ([estimation.md §5.1](estimation.md#51-why-the-variance-is-so-large-and-what-it-does-and-does-not-mean)).
The only task on its estimate was the CI gate (+4 %), which is bound by runner time. The use of AI is disclosed
in [ai-use-record.md](../ai-use-record.md). Every number here comes from a tool run or a CI run, and each member
must still record what they checked.

## 12. Lessons learned

1. **Freeze the measurement methods before the work starts.** The plan was written in parallel with the area work,
   so the executors used their own methods for EC-3, EC-5 and EC-9, and the criteria could only be partly
   measured. Next time, hand the EC table to whoever executes, human or agent, as an input.
2. **Two-sided assertions find the expensive defects.** The most damaging defects were found by comparing the UI
   or API answer with the read-back of stock and journal (DEF-01, -02, -03, -08), not by the HTTP status.
3. **Strict expected-fail markers make fix verification automatic.** When DEF-01 was fixed, its markers turned
   red until they were removed, so the fix could not land unnoticed.
4. **Measurement consistency is part of the result.** A gate that differed only by a tsconfig, and a load test on a
   shared machine, would both have given misleading numbers. Both were caught, re-measured and recorded.
5. **Mutation testing strengthened the tests rather than finding product defects.** The 15 killable baseline survivors led to
   10 new tests (plus UT-MK-11 for one operator-v2 survivor), and those tests now guard the fixed undo rule.
6. **Agent speed moves the bottleneck to people.** The day took 2.5 hours. The remaining critical path is
   human: members committing and understanding their own areas (PJ-02, PJ-04).

## 13. Approvals

| Member | Role | Accepts this report and the HOLD recommendation |
|---|---|---|
| 23I-0053 | Area 1 owner | pending (F1) |
| 24P-3039 | Area 2 owner | pending (F1) |
| 24I-3061 | Area 3 owner | pending (F1) |

## 14. Change log

| Version | Date | Change | By |
|---|---|---|---|
| 1.0 (draft) | 2026-11-29, after CP-3 | First completion report from the area final runs, the after-fix re-runs and the CI runs. Recommendation HOLD (No-go) | Coordinator (AI agent for M1 23I-0053) |
