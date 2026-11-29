# Exit and release criteria

| Item | Value |
|---|---|
| Version | 1.0 — 2026-11-29 (targets fixed **before** execution) |
| Evaluated | First at CP4/S5 on the working day, then finally at F2 on the submission commit ([test-plan.md §9](test-plan.md#9-schedule)) |
| Risk link | Scores and levels from [risk-register.md](risk-register.md). Each criterion cites the risks it closes |
| Placeholders | `«TBD: from final run»` = filled from the final measured run. No value below is a result yet |

## 1. Headline release criteria (shown as actual vs target in the final report)

| RC | Criterion | Type | Highest risks covered |
|---|---|---|---|
| **RC-1** | **EC-1**: business-rule code fully covered, and no open S1/S2 defect in BR-01/BR-04 | Functional | PR-04 (VH 25), PR-01 (H 10) |
| **RC-2** | **EC-3**: p95 response time and failure rate of W1/W2 at 5 VUs | Performance | PR-11 (M 9), PR-09 (H 10) |
| **RC-3** | **EC-5**: every access-matrix decision as expected | Security | PR-06 (H 10), PR-07 (H 15) |

RC-1 and RC-3 are tied to the highest product risks. EC-2 (mutation, PR-01/PR-04) and EC-4
(accessibility) are also release criteria. The final report shows all five, and the three above
form the headline chart.

## 2. Criteria

| ID | Type | Criterion | Linked risks | Metric | Target | Measurement method / tool | Actual | Met? |
|---|---|---|---|---|---|---|---|---|
| **EC-1a** | Functional (white-box) | Business-rule code (BRC) fully exercised | PR-04, PR-01, PR-03, PR-02 | Statement coverage and branch coverage of the BRC (`AddProduct` L114–180, `ConsumeProduct` L367–421, `UndoBooking` L1487–1546) | **100 % statements and 100 % branches** | PHPUnit 13 + Xdebug 3.5 in coverage mode with path/branch coverage on (`pathCoverage="true"` / `--path-coverage`); HTML/Clover report filtered to the three methods; branch coverage = covered branches / branches | Stmt «TBD: from final run» %, Branch «TBD: from final run» % | «TBD» |
| **EC-1b** | Functional (defects) | No open severe defect in the boundary and state rules | PR-01, PR-04 | Open issues with `type:defect` + `rule:BR-01` or `rule:BR-04` + `severity:S1` or `severity:S2` | **0** | GitHub Issues query (§3) at the time of the final run | «TBD: from final run» | «TBD» |
| **EC-2** | Functional (test strength) | Injected faults in the BRC are detected; no undetected fault on the BR-01 limit lines | PR-01, PR-04, PR-03 | (a) MSI on BRC mutants; (b) escaped mutants on L120, L372 and L418 | **(a) MSI ≥ 80 %; (b) 0 escaped**, unless a mutant is shown to be equivalent (argument recorded) | Infection 0.35 (default mutators + the 2 custom mutators), JSON log `stats` restricted to BRC lines; covered-code MSI reported alongside | MSI «TBD: from final run» %, escaped on limit lines «TBD: from final run» | «TBD» |
| **EC-3** | Performance | W1/W2 stay responsive for a small team of concurrent users | PR-11, PR-09 | (a) p95 of `http_req_duration` over all W1/W2 requests; (b) unexpected failure rate `http_req_failed`; (c) reconciliation invariant after the run | **(a) p95 ≤ 1000 ms; (b) < 1 %; (c) holds for 100 % of products** | k6 2.4.0 against `perf` :18085 (after a functional smoke). Profile: 30 s ramp-up to **5 VUs**, 3 min steady state. Each iteration: POST add 1 → POST consume 1 → GET product (SQE Keyboard), think time 1 s. Consume only uses stock bought in the same iteration, so any 4xx/5xx is unexpected. k6 thresholds + `--summary-export`; invariant via SQL after the run | p95 «TBD: from final run» ms; failures «TBD: from final run» %; invariant «TBD» | «TBD» |
| **EC-4** | Usability / accessibility | The fixed screen has no critical or serious WCAG barrier | PR-10 | Number of axe-core violations with impact `critical` or `serious` (tags `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`) on the fixed screen in 3 states: initial, after a validation error, after a successful submit | **0** (before/after counts reported); supporting: Lighthouse accessibility score ≥ 90 | @axe-core/playwright 4.14 inside Playwright on `ux` :18083; Lighthouse 13.6 (accessibility category). Screen: «TBD: `/purchase` or `/consume`, chosen by Area 3» | Before «TBD», after «TBD: from final run»; Lighthouse «TBD» | «TBD» |
| **EC-5** | Security | Every subject can do exactly what its role allows, and nothing more | PR-06, PR-07 | Share of access-matrix cells whose observed decision equals the expected decision; number of unexpected *allow* cells | **100 % match; 0 unexpected allows.** Every denied write gets 401/403 and leaves `stock_amount` and the bookings unchanged | Playwright (API request context + browser) on `sec` :18084. Matrix: 4 subjects (manager `STOCK`, clerk `STOCK_PURCHASE`, no credentials, invalid credentials) × 10 actions (§4) = 40 cells; expectations fixed from FR-10 and the roles table before the run | «TBD: from final run» / 40 match; unexpected allows «TBD» | «TBD» |
| EC-6 | Security (supporting) | Error responses reveal no server internals (A-03) | PR-07 | API error responses that contain `error_details`, `stack_trace`, `file` or an absolute filesystem path, across the negative-test corpus (403, 400 validation, invalid JSON, non-numeric amount/product id) | **0**; no ZAP passive alert of risk High/Medium in the information-disclosure family | pytest assertions on every negative response; ZAP 2.17 passive report of the same traffic | «TBD: from final run» | «TBD» |
| EC-7 | Functional (coverage of requirements) | Every requirement is demonstrated by a passing test | all PR | Requirements coverage as defined in [gqm.md](gqm.md) M1.1: FR/BR with ≥ 1 passing test / 15 | **100 % (15/15)**; also list requirements with any failing test (M1.2) | Traceability tags + JUnit XML of the final run | «TBD: from final run» /15 | «TBD» |
| EC-8 | Security (supporting) | No known critical/high vulnerability is left unassessed in runtime dependencies | PR-12 | Critical/high advisories from `composer audit` and `yarn audit` without a triage decision | **0 untriaged** (each advisory is fixed, or recorded as not reachable in W1/W2 with a reason) | `php ../tools/composer.phar audit --format=json`; `npx --yes yarn@1.22.22 audit --json`; triage table in the completion report | «TBD: from final run» | «TBD» |
| EC-9 | Reliability (supporting) | After a crash during writes, the system comes back consistent | PR-09 | (a) Time from forced termination to the first successful `GET /api/system/info`; (b) products violating the reconciliation invariant | **(a) ≤ 60 s; (b) 0** | Failure-and-recovery script on `perf`: write burst → kill the PHP server process → `grocyctl.py start` → poll → invariant check | (a) «TBD» s; (b) «TBD» | «TBD» |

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
auth middleware before the run, and the expectation is fixed then «TBD: confirmed status»; a deny
with either code plus no stock change counts as a match.

## 5. Release decision rule

| Outcome | Rule |
|---|---|
| **Go** | RC-1, RC-2, RC-3, EC-2 and EC-4 met; EX-1…EX-5 of the test plan met |
| **Conditional go** | A release criterion is missed, but the gap is quantified and there is a documented workaround, and all three members accept the residual risk in the completion report. Never allowed for an open S1 |
| **No-go** | Any open S1, or an unexpected allow in EC-5 |

Decision at F2: «TBD: Go / Conditional go / No-go», with the reason «TBD».

## 6. Change log

| Version | Date | Change | By |
|---|---|---|---|
| 1.0 | 2026-11-29 | Criteria EC-1…EC-9, headline RC-1…RC-3, targets and methods fixed before execution | Test management (shared) |
| «TBD» | «TBD» | Actuals filled from the final run | Coordinator |
