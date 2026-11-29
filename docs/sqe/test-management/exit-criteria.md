# Exit and release criteria

| Item | Value |
|---|---|
| Version | 1.1 — 2026-11-29: actual values and verdicts added at CP-3 (16:10). **Targets unchanged from 1.0** |
| Evaluated | First at CP4/S5 on the working day, then finally at F2 on the submission commit ([test-plan.md §9](test-plan.md#9-schedule)) |
| Risk link | Scores and levels from [risk-register.md](risk-register.md). Each criterion cites the risks it closes |
| Values | From the area final runs, the after-fix re-runs (PR #2) and CI runs 46254966341 / 46255745215. The F2 run on the submission commit is still to come; until then these values stand |

## 1. Headline release criteria (shown as actual vs target in the final report)

| RC | Criterion | Type | Highest risks covered |
|---|---|---|---|
| **RC-1** | **EC-1**: business-rule code fully covered, and no open S1/S2 defect in BR-01/BR-04 | Functional | PR-04 (VH 25), PR-01 (H 10) |
| **RC-2** | **EC-3**: p95 response time and failure rate of W1/W2 at 5 VUs | Performance | PR-11 (M 9), PR-09 (H 10) |
| **RC-3** | **EC-5**: every access-matrix decision as expected | Security | PR-06 (H 10), PR-07 (H 15) |

RC-1 and RC-3 are tied to the highest product risks. EC-2 (mutation, PR-01/PR-04) and EC-4
(accessibility) are also release criteria. The final report shows all five, and the three above
form the headline chart.

### 1.1 Release criteria — actual vs target (CP-3, 2026-11-29 16:10)

| RC | Target | Actual | Met? |
|---|---|---|---|
| **RC-1** (EC-1) | BRC 100 % statements and 100 % branches; **0** open S1/S2 defects on BR-01/BR-04 | 100 % / 100 % (all in-scope methods, 121 tests after the fix); **5 open**: DEF-02 (S1, BR-04), DEF-03 (S2, BR-01), DEF-08 (S2, BR-04), DEF-09 (S2, BR-01), DEF-13 (S2, BR-01). DEF-01 closed via PR #2 | **No**: coverage met, defect part not met |
| **RC-2** (EC-3) | 5 VUs: p95 ≤ 1000 ms; unexpected failures < 1 %; invariant holds after the run | p95 **320.0 ms** in the worst 5-VU run (59.1 ms in the other); **0.0 %** failures (0 of 16,663 steady-state requests in R1–R4). Invariant: **not measured**, because the load was the read `GET /api/stock/products/1` only | **Met for (a) and (b)**; (c) not measured; the profile deviates from the plan |
| **RC-3** (EC-5) | 100 % of access decisions as expected; 0 unexpected allows | **19/20 = 95 %**, with 20 of the planned 40 cells run. 1 recorded allow: AC-12, the clerk can open `/consume` (page render; the submit is still refused with 403 and stock is unchanged). 0 allows of a state-changing action | **No** |

Also release criteria: **EC-2 met** (MSI 97.17 %, 0 escaped mutants on the limit lines). **EC-4 met** on `/consume`
(6 critical/serious axe rules → 0; Lighthouse 54 → 100; 2 of the 3 planned states audited). The three headline
criteria are shown as a table and not as a chart, because their units differ (percent, count, milliseconds).

## 2. Criteria

| ID | Type | Criterion | Linked risks | Metric | Target | Measurement method / tool | Actual | Met? |
|---|---|---|---|---|---|---|---|---|
| **EC-1a** | Functional (white-box) | Business-rule code (BRC) fully exercised | PR-04, PR-01, PR-03, PR-02 | Statement coverage and branch coverage of the BRC (`AddProduct` L114–180, `ConsumeProduct` L367–421, `UndoBooking` L1487–1546) | **100 % statements and 100 % branches** | PHPUnit 13 + Xdebug 3.5 in coverage mode with path/branch coverage on (`pathCoverage="true"` / `--path-coverage`); HTML/Clover report filtered to the three methods; branch coverage = covered branches / branches | **Stmt 100 %, Branch 100 %** of the BRC, in every in-scope method, before and after the DEF-01 fix (121 tests). The AddProduct raw figures (81.82 % lines, 86.44 % branches) include 20 label-printer lines and 8 branches at L225–L294, outside the BRC range L114–180 and out of scope ([coverage.md §3](../area1/coverage.md)) | **Yes** |
| **EC-1b** | Functional (defects) | No open severe defect in the boundary and state rules | PR-01, PR-04 | Open issues with `type:defect` + `rule:BR-01` or `rule:BR-04` + `severity:S1` or `severity:S2` | **0** | GitHub Issues query (§3) at the time of the final run | **5**: DEF-02 (S1, BR-04), DEF-03 (S2, BR-01), DEF-08 (S2, BR-04), DEF-09 (S2, BR-01), DEF-13 (S2, BR-01). DEF-01 (S1, BR-04) is closed. Counted from the "Linked FR/BR" column of [defect-log.md](../defects/defect-log.md), because the GitHub issues were still being filed at CP-3 | **No** |
| **EC-2** | Functional (test strength) | Injected faults in the BRC are detected; no undetected fault on the BR-01 limit lines | PR-01, PR-04, PR-03 | (a) MSI on BRC mutants; (b) escaped mutants on L120, L372 and L418 | **(a) MSI ≥ 80 %; (b) 0 escaped**, unless a mutant is shown to be equivalent (argument recorded) | Infection 0.35 (default mutators + the 2 custom mutators), JSON log `stats` restricted to BRC lines; covered-code MSI reported alongside | **(a) MSI 97.17 %** after the fix (353 mutants: 341 killed, 2 timed out, 10 escaped, all argued equivalent in [mutation.md](../area1/mutation.md)); covered-code MSI 97 %. Before the fix: 97.06 % local, 97.35 % CI (340); baseline 92.94 %. **(b) 0 escaped** on L120, L372 and L418. 4 custom operators were used instead of 2 | **Yes** |
| **EC-3** | Performance | W1/W2 stay responsive for a small team of concurrent users | PR-11, PR-09 | (a) p95 of `http_req_duration` over all W1/W2 requests; (b) unexpected failure rate `http_req_failed`; (c) reconciliation invariant after the run | **(a) p95 ≤ 1000 ms; (b) < 1 %; (c) holds for 100 % of products** | k6 2.4.0 against `perf` :18085 (after a functional smoke). Profile: 30 s ramp-up to **5 VUs**, 3 min steady state. Each iteration: POST add 1 → POST consume 1 → GET product (SQE Keyboard), think time 1 s. Consume only uses stock bought in the same iteration, so any 4xx/5xx is unexpected. k6 thresholds + `--summary-export`; invariant via SQL after the run | **(a)** p95 at 5 VUs: 59.1 ms (R3) and **320.0 ms** (R4, the worst); at 1 VU: 13.2 / 13.3 ms. **(b)** 0.0 % unexpected failures (0 of 16,663 steady-state requests). **(c) not measured**: the load ran only on `GET /api/stock/products/1`, which does not change stock. **Deviations from the method:** a read instead of the add → consume → GET mix; 10 s ramp + 60 s steady instead of 30 s + 3 min; extra 1-VU runs; Area 3 also checked its own limits (≤ 500 ms at 1 VU, ≤ 1500 ms at 5 VUs), but this verdict uses the stricter EC-3 target. The 5-VU runs are bimodal (R3 88.9 req/s, R4 25.3 req/s); the port-exhaustion explanation was tested and rejected (diagnostic run: 31.1 req/s, p95 209.8 ms) ([performance.md §2](../area3/performance.md)) | **Partly**: (a) and (b) met, (c) not measured |
| **EC-4** | Usability / accessibility | The fixed screen has no critical or serious WCAG barrier | PR-10 | Number of axe-core violations with impact `critical` or `serious` (tags `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`) on the fixed screen in 3 states: initial, after a validation error, after a successful submit | **0** (before/after counts reported); supporting: Lighthouse accessibility score ≥ 90 | @axe-core/playwright 4.14 inside Playwright on `ux` :18083; Lighthouse 13.6 (accessibility category). Screen: **`/consume`**, chosen by Area 3 (lowest Lighthouse score, most violated rules) | **Before:** 6 critical/serious rules (3 critical, 3 serious), 17 nodes in the initial state; 6 rules / 19 nodes with a product picked. **After:** 0 / 0 in both states. **Lighthouse 54 → 100.** The validation-error and success states were not audited (the product-picked state was audited instead). The fix in `views/consume.blade.php` is still uncommitted (F1) | **Yes** for the 2 audited states; the third state was not measured |
| **EC-5** | Security | Every subject can do exactly what its role allows, and nothing more | PR-06, PR-07 | Share of access-matrix cells whose observed decision equals the expected decision; number of unexpected *allow* cells | **100 % match; 0 unexpected allows.** Every denied write gets 401/403 and leaves `stock_amount` and the bookings unchanged | Playwright (API request context + browser) on `sec` :18084. Matrix: 4 subjects (manager `STOCK`, clerk `STOCK_PURCHASE`, no credentials, invalid credentials) × 10 actions (§4) = 40 cells; expectations fixed from FR-10 and the roles table before the run | **19 / 20 match (95 %)**. Only **20 of the 40 planned cells** were run: 3 subjects (anonymous, clerk, manager), 9 expected-allow and 11 expected-deny decisions, including user administration and API-key listing. Not run: the by-barcode routes and the forged-cookie subject. API invalid-key and undo-transaction cells are covered by Area 2 (C8 24/24, C9 16/16, [api-coverage.md](../area2/api-coverage.md)). **Unexpected allows: 1 recorded** (AC-12, page render, DEF-14); 0 allows of a state-changing action. Every denied write got 401/403 and left stock and bookings unchanged | **No** |
| EC-6 | Security (supporting) | Error responses reveal no server internals (A-03) | PR-07 | API error responses that contain `error_details`, `stack_trace`, `file` or an absolute filesystem path, across the negative-test corpus (403, 400 validation, invalid JSON, non-numeric amount/product id) | **0**; no ZAP passive alert of risk High/Medium in the information-disclosure family | pytest assertions on every negative response; ZAP 2.17 passive report of the same traffic | **≥ 22** of the 95 error responses in the generated API corpus contain `error_details` with stack trace, file and absolute path (all 13 × HTTP 500, all 3 × 403, the 6 content-type 400s; a lower bound, because bodies are logged truncated). API-SEC-02/03/04/10 xfail; SC-03: 403 body with a 27-frame trace. ZAP: 0 High alerts and no Medium in the information-disclosure family (`X-Powered-By` is Low) | **No** (DEF-05) |
| EC-7 | Functional (coverage of requirements) | Every requirement is demonstrated by a passing test | all PR | Requirements coverage as defined in [gqm.md](gqm.md) M1.1: FR/BR with ≥ 1 passing test / 15 | **100 % (15/15)**; also list requirements with any failing test (M1.2) | Traceability tags + JUnit XML of the final run | **15 /15 (100 %)**. M1.2: 1/15 fully passing (BR-02) ([traceability.md](traceability.md)) | **Yes** |
| EC-8 | Security (supporting) | No known critical/high vulnerability is left unassessed in runtime dependencies | PR-12 | Critical/high advisories from `composer audit` and `yarn audit` without a triage decision | **0 untriaged** (each advisory is fixed, or recorded as not reachable in W1/W2 with a reason) | `php ../tools/composer.phar audit --format=json`; `npx --yes yarn@1.22.22 audit --json`; triage table in the completion report | **0 untriaged.** No critical or high advisory exists: Composer 114 packages, 0 advisories; yarn 48 packages, 1 moderate (moment 2.30.1, CVE-2026-17495), triaged as not reachable, with an upgrade to 2.31.0 recommended (DEP-01). OWASP Dependency-Check was not run (the NVD download takes hours) | **Yes** |
| EC-9 | Reliability (supporting) | After a crash during writes, the system comes back consistent | PR-09 | (a) Time from forced termination to the first successful `GET /api/system/info`; (b) products violating the reconciliation invariant | **(a) ≤ 60 s; (b) 0** | Failure-and-recovery script on `perf`: write burst → kill the PHP server process → `grocyctl.py start` → poll → invariant check | **(a) not measured**: the process kill was not run. The recovery test injected a storage fault (an SQLite trigger) and a 2 s exclusive lock instead; the lock was absorbed in 2.14 s with HTTP 200 and no duplicate. **(b) violated in 2 of 2 storage-fault runs**: W1 journal +6 vs stock 3, W2 journal net 1 vs stock 3, after the natural retry (DEF-08) | **No** |

## 3. Measurement details

**EC-1b query.** Run on GitHub; read-only:

```text
is:issue is:open label:type:defect label:severity:S1,severity:S2 label:rule:BR-01,rule:BR-04
```

A deferred defect is still **open**. A deferral does not make EC-1b pass. If EC-1b is not met,
the completion report states the residual risk and the workaround.

**EC-2 and confirmed defects.** Infection only runs on a green suite. Tests that document a
confirmed, still-open defect (for example A-02, if confirmed) are kept in a separate PHPUnit
group that the mutation run excludes. The report lists that group, so the MSI is never computed
over tests that hide a known failure. Mutants on lines whose correct behaviour is the defect
itself are reported separately rather than counted as "escaped".

**Why these targets.**

| Target | Rationale |
|---|---|
| 100 % statement/branch (EC-1a) | The BRC is small (≈ 180 lines) and holds the Very-high/High rules; full branch coverage is affordable. The freezer flag is a constant, so it needs a separate PHP process (risk-register PR-02) |
| MSI ≥ 80 % (EC-2) | Higher than the common 60–70 % because the scope is only the business rules. 0 escaped on the limit lines because an off-by-one there is exactly PR-01 |
| p95 ≤ 1000 ms, < 1 % failures at 5 VUs (EC-3) | The 1-second limit for keeping the user's flow of thought on a form submit. 5 VUs ≈ a small shop with several clerks or scanners. The built-in server is single-process, so this is a worst-case set-up |
| 0 critical/serious axe violations (EC-4) | Critical and serious violations block or seriously hinder keyboard and screen-reader users in W1/W2; moderate/minor ones are reported but do not gate |
| 100 % matrix match (EC-5) | One unexpected allow is a security defect of impact 5 (PR-06); no tolerance makes sense |

## 4. Access-matrix actions for EC-5

| # | Action | Manager (`STOCK`) | Clerk (`STOCK_PURCHASE`) | No credentials | Invalid credentials (wrong API key / forged session cookie) |
|---|---|---|---|---|---|
| 1 | Open `/purchase` and submit a purchase | allow | allow | deny (redirect to login) | deny (redirect to login) |
| 2 | Open `/consume` and submit a consume | allow | **deny**: submit refused, stock unchanged | deny (redirect to login) | deny (redirect to login) |
| 3 | Open `/stockjournal` and undo a booking | allow | **deny**: undo refused, stock unchanged | deny (redirect to login) | deny (redirect to login) |
| 4 | `POST /api/stock/products/{id}/add` | allow | allow | deny 401 | deny 401 |
| 5 | `POST /api/stock/products/by-barcode/{barcode}/add` | allow | allow | deny 401 | deny 401 |
| 6 | `POST /api/stock/products/{id}/consume` | allow | **deny 403** | deny 401 | deny 401 |
| 7 | `POST /api/stock/products/by-barcode/{barcode}/consume` | allow | **deny 403** | deny 401 | deny 401 |
| 8 | `POST /api/stock/bookings/{id}/undo` | allow | **deny 403** (`STOCK_EDIT`) | deny 401 | deny 401 |
| 9 | `POST /api/stock/transactions/{id}/undo` | allow | **deny 403** (`STOCK_EDIT`) | deny 401 | deny 401 |
| 10 | `GET /api/stock/products/{id}` | allow | allow | deny 401 | deny 401 |

Rows 1–10 × 4 subjects = 40 cells. For the browser rows (1–3), the expected decision is judged by
**effect**: can the action be completed and does stock change. HTTP status is not the test,
because the pages render without a server-side permission check (CR-07). The "invalid credentials"
subject uses a wrong API key for the API rows and a forged session cookie for the browser rows.
The exact deny status code for unauthenticated API calls (401 vs 403) is checked against Grocy's
auth middleware before the run, and the expectation is fixed then. **Confirmed: 401** for API calls with no
credentials or an invalid key (AC-02; Area 2 C8 on all 8 operations), 302 → `/login` for pages without a session
(AC-01), and 403 for a missing permission. A deny with either code plus no stock change counts as a match.

## 5. Release decision rule

| Outcome | Rule |
|---|---|
| **Go** | RC-1, RC-2, RC-3, EC-2 and EC-4 met; EX-1…EX-5 of the test plan met |
| **Conditional go** | A release criterion is missed, but the gap is quantified and there is a documented workaround, and all three members accept the residual risk in the completion report. Never allowed for an open S1 |
| **No-go** | Any open S1, or an unexpected allow in EC-5 |

Decision at CP-3 (2026-11-29 16:10), to be confirmed at F2: **No-go (HOLD)**. Reasons:
(1) an S1 is open: DEF-02, undoing one purchase deletes another purchase's merged stock (SC-10: stock 4 → 6 → 4);
(2) RC-1 is not met (5 open S1/S2 on BR-01/BR-04);
(3) RC-3 is not met (19/20; 20 of 40 cells).
A conditional go is not allowed while an S1 is open. EC-6 and EC-9 are also not met. The full argument is in
[completion-report.md §10](completion-report.md#10-release-or-hold-recommendation).

## 6. Change log

| Version | Date | Change | By |
|---|---|---|---|
| 1.0 | 2026-11-29 | Criteria EC-1…EC-9, headline RC-1…RC-3, targets and methods fixed before execution | Test management (shared) |
| 1.1 | 2026-11-29, after CP-3 | Actual and Met? filled for EC-1…EC-9 (targets unchanged). §1.1 "actual vs target" for RC-1…RC-3 added. 401 confirmed for unauthenticated API calls. Decision No-go (HOLD) recorded, to be confirmed at F2 | Coordinator (AI agent for M1 23I-0053) |
