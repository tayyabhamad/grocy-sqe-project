# Risk register — Grocy 4.7.1 stock module (W1 Purchase / W2 Consume)

| Item | Value |
|---|---|
| Version | 1.1 — 2026-11-29: residual risk after testing added at CP-3 (§4 last column, §6). §1–§5 are the v1.0 planning baseline and are unchanged; the "Status (v1.0)" column shows the state before execution |
| Used by | [test-plan.md](test-plan.md) §4 (approach by risk level), [exit-criteria.md](exit-criteria.md), [progress-report-template.md](progress-report-template.md) |
| Code references | Line numbers refer to the baseline commit `146f73a` (Grocy 4.7.1) as read on 2026-11-29 |
| Review | Re-scored at every progress report (control points in test-plan §9). New defects can raise L, verified fixes can lower it. |

## 1. Scales and levels

**Likelihood (L)** that the failure is present in or reachable through W1/W2:

| L | Label | Meaning in this project |
|---|---|---|
| 1 | Rare | Only reachable through very unusual conditions; mature code path used everywhere in Grocy |
| 2 | Unlikely | Explicit guards exist; failure needs a special condition (float edge, crash at an exact moment) |
| 3 | Possible | Complex logic or environment dependence; no direct evidence of a fault |
| 4 | Likely | Code reading shows a gap, or the code is known to be hard to get right (compound conditions, flags) |
| 5 | Almost certain | Already observed, or code reading shows the faulty path directly |

**Impact (I)** if the failure happens:

| I | Label | Meaning in this project |
|---|---|---|
| 1 | Negligible | Cosmetic, no effect on stock or on task completion |
| 2 | Minor | Inconvenience; result correct or trivially corrected |
| 3 | Moderate | Wrong result or barrier with a workaround; or information exposure without data change |
| 4 | Major | Business rule violated, wrong stock/due date on the shared record, or a user group cannot finish W1/W2 |
| 5 | Severe | Silent corruption of the shared record (stock and journal disagree), stock changed without permission, or W1/W2 blocked |

**Score = L × I.** Possible products are 1–6, 8–10, 12, 15, 16, 20, 25 (17–19 cannot occur).

| Level | Score | Test depth (full definition in [test-plan.md §4.2](test-plan.md#42-depth-by-risk-level)) |
|---|---|---|
| **Very high (VH)** | 20–25 | Exhaustive within the rule: state transition (all valid and invalid transitions, 1-switch sequences) + MC/DC on every decision + 100 % branch + mutation with no surviving non-equivalent mutant on the rule's lines + 3-value BVA + API negative tests + E2E use case + reconciliation invariant; peer review of the test design |
| **High (H)** | 10–16 | Thorough: MC/DC (MCC for ≤ 3 conditions) + 100 % branch + mutation + 3-value BVA + decision table / state transition where applicable + API negative tests + ≥ 1 E2E flow. Non-functional: a dedicated scenario with a numeric threshold plus negative probes |
| **Medium (M)** | 5–9 | Focused: EP (each invalid class) + 2-value BVA, decision table where ≥ 2 conditions; non-functional: tool-based scan with a pass/fail threshold plus one manual check |
| **Low (L)** | 1–4 | Smoke: one positive test, or used as the oracle of other tests; 10-minute exploratory charter |

The level decides the **depth**; the quality characteristic decides the **technique family**
(for example, a High security risk gets a full access matrix, not MC/DC).

## 2. Evidence from code reading (plan time)

These observations come from reading the in-scope code while writing this register. They are
**not test results**. Each one is a test target and is confirmed or refuted by the owning area.

| ID | Observation | Location | Drives |
|---|---|---|---|
| CR-01 | A consume with `stock_entry_id` is checked against the product (or location) total, not against the selected entry. The loop stops after that entry and never checks that the full amount was consumed, so a partial consume can be reported as a success | `StockService` L405–421, L428–511 | PR-05 |
| CR-02 | Consume tests for the key `transaction_type` and then reads the key `transactiontype`, so the parameter is silently ignored | `StockApiController` L282–284 | PR-13 |
| CR-03 | Error details are switched on: `addErrorMiddleware(true, …)`. For API routes the exception handler adds `stack_trace`, `file` and `line` | `app.php` L121; `ExceptionController` L53–59 | PR-07 |
| CR-04 | AddProduct and ConsumeProduct write the `stock_log` and `stock` rows as separate statements with no DB transaction. MergeProducts (L1702) and CompactStockEntries (L1793) do use `beginTransaction()` | `StockService` L249–276, L449–507 | PR-09 |
| CR-05 | The tare-weight consume uses `abs()`. The `amount <= 0` guard runs before the gross→net conversion, so a converted amount of 0, or a negative one turned positive by `abs()`, is never checked again | `StockService` L372, L387–399 | PR-03, PR-01 |
| CR-06 | The undo dependency check counts only later bookings whose `correlation_id IS NOT NULL` (`!= :3` compares with NULL for purchases). Plain consume bookings have no correlation_id. The undo then deletes **all** stock rows of the `stock_id` | `StockService` L1505, L1514–1515 | PR-04 (A-02) |
| CR-07 | The `/purchase` and `/consume` pages render with no server-side permission check. Menu entries are disabled only on the client | `StockController` L37–47, L317–328; `public/js/grocy.js` L868 | PR-06 |
| CR-08 | The rejection message says "current unopened stock amount", but opened entries are counted (`excludeOpened = false`) | `StockService` L403, L412, L420 | PR-10 |
| CR-09 | A non-numeric `amount` or `productId` raises a `TypeError` (typed `int`/`float` parameters, no `strict_types`). `catch (\Exception)` does not catch it, so the request ends in the error handler as a 500 | `StockService` L112, L365; `StockApiController` L151, L318 | PR-07, PR-13 |

## 3. Register — identification and analysis

### 3.1 Product risks

| ID | Risk (what could go wrong, where) | Refs | L | I | Score | Level |
|---|---|---|---|---|---|---|
| PR-01 | **Consume beyond stock / non-positive amounts (BR-01).** A purchase or consume with amount ≤ 0 is accepted, or a consume above the available stock (product total, or the total at the given location) is accepted, leaving negative or wrong stock. Guards exist at `AddProduct` L120, `ConsumeProduct` L372 and L412–421. The remaining likelihood comes from float limits (5 vs 5.0000001) and the tare path (CR-05) | FR-03, FR-06, BR-01 | 2 | 5 | 10 | H |
| PR-02 | **Wrong default due date (BR-02).** This 4-condition decision at L157 (freezing flag ∧ location given ∧ `is_freezer` ∧ `default_best_before_days_after_freezing ≥ −1`), followed by the else-if chain (−1 ⇒ 2999-12-31, > 0 ⇒ today + n, else today), uses two different `strtotime` formulations (L165, L174), and an unknown location is checked only on this path (L148). A wrong due date also changes W2, because consume order is first-due-first-out | FR-02, BR-02, FR-05 | 3 | 4 | 12 | H |
| PR-03 | **Tare-weight miscalculation (BR-03).** The gross→net conversion has two exact-amount flags (L132–135, L389–392). Purchase requires gross > tare + stock (L137); consume allows gross ≥ tare (L393). On consume, `abs()` (L398) books a gross reading *above* tare + stock as a consume of the difference, and gross = tare + stock gives a net amount of 0 (CR-05) | FR-04, BR-03 | 4 | 4 | 16 | H |
| PR-04 | **Undo leaves stock and journal inconsistent (BR-04, A-02).** A purchase whose stock entry was already partly consumed can be undone (CR-06), and the undo deletes the whole remaining stock row. Example: purchase 10 → consume 4 → undo the purchase gives stock 0 with active journal −4. A later undo of the consume then creates 4 units from nothing. The stock and the journal (the shared record) disagree silently | FR-09, BR-04, A-02 | 5 | 5 | 25 | VH |
| PR-05 | **Wrong entries or wrong amount when consume is restricted (FR-05/FR-08).** With `stock_entry_id`, a request larger than the entry but within the product total can succeed while consuming only the entry (CR-01). The FIFO/opened-first order from the view `stock_next_use` and the location filter (`GetProductStockEntries` L866–886) decide which rows are reduced | FR-05, FR-08 | 4 | 4 | 16 | H |
| PR-06 | **Authorisation bypass (FR-10).** A clerk (`STOCK_PURCHASE` only), a client with no credentials or one with an invalid API key consumes or undoes stock. The API actions check permissions (`StockApiController` L87, L259, L888, L903), but the pages have no server-side check (CR-07), and other routes reach the same service methods: by-barcode add/consume (L162, L328) and undo transaction (L901) | FR-10, UC-06 | 2 | 5 | 10 | H |
| PR-07 | **Information disclosure in error responses (A-03).** API error bodies include the stack trace, file and line (CR-03). Permission checks run outside the action's try/catch (L87, L259), so a 403 goes through this handler, which matches the observation on a 403. A non-numeric input gives a 500 with details (CR-09). Absolute server paths and code structure are exposed | A-03, FR-10 | 5 | 3 | 15 | H |
| PR-08 | **Duplicate bookings on retry (A-01).** POST add/consume have no idempotency key or duplicate detection; each call gets a fresh `uniqid()` transaction (L186, L425). A client retry after a time-out, or a double click on the purchase/consume form, books twice | FR-01, FR-05, A-01 | 4 | 3 | 12 | H |
| PR-09 | **Non-atomic writes on storage failure.** Without a DB transaction (CR-04), a crash, `database is locked` or disk-full between the `stock_log` and `stock` writes leaves a booking with no stock effect, or a consume applied to only part of the entries | FR-01, FR-05, FR-09 | 2 | 5 | 10 | H |
| PR-10 | **Usability and accessibility barriers on the purchase/consume forms.** The jQuery/Bootstrap widgets (product combobox, date picker, numeric spin inputs, toast confirmations) may lack accessible names, a logical focus order or live-region announcements (WCAG 2.1 A/AA). Some messages mislead (CR-08) | FR-01, FR-05, UC-01, UC-03 | 3 | 3 | 9 | M |
| PR-11 | **Performance under concurrent users.** The PHP built-in server handles one request at a time (no worker pool on Windows) and SQLite serialises writes, so 5 concurrent users queue. `GetProductDetails` runs on every add/consume (L125, L382). Check-then-write in consume (L412–421, then L428 ff.) is not atomic: a multi-worker server could let two concurrent consumes of the last units both pass. The single-process server cannot reproduce this race, so it is kept as residual risk | FR-01, FR-05, FR-06 | 3 | 3 | 9 | M |
| PR-12 | **Known-vulnerable dependencies.** PHP packages (`composer.lock` → `packages/`) and front-end packages (`yarn.lock` → `public/packages/`, jQuery-era libraries served to every user) may carry published advisories | security (all FR) | 3 | 3 | 9 | M |
| PR-13 | **Weak API input handling and type juggling.** `transaction_type` in consume is ignored (CR-02). `spoiled` and `exact_amount` pass through unvalidated (`StockApiController` L276–279, L305–309): the string `"false"` is coerced to `true` for the `bool $spoiled` parameter. `stock_entry_id` is not validated. SQL is built by string concatenation in `GetProductStockEntries` (L868–886), guarded only by `is_numeric` + `LocationExists`. Non-numeric values cause a 500 (CR-09) | FR-05, FR-07, FR-08 | 4 | 2 | 8 | M |
| PR-14 | **SQLite version incompatibility (ENV-01).** With the SQLite 3.54.1 bundled in PHP 8.5.13 for Windows, migration 0210 and product inserts fail ("VIEWs and/or subqueries nested too deep"). Local runs use 3.53.4 (swapped DLL) and CI uses the runner's distro SQLite, so results can differ by environment, and every fresh install by a teammate hits the failure again | platform (all FR) | 3 | 4 | 12 | H |
| PR-15 | **Wrong values in read/report functions.** The aggregate `stock_amount` (`GET /api/stock/products/{id}`, `/stockoverview`) or the spoiled flag in the journal disagrees with the stock rows and bookings. These are DB views used throughout Grocy and returned directly | FR-07, FR-11 | 1 | 3 | 3 | L |

### 3.2 Project risks

| ID | Risk | L | I | Score | Level |
|---|---|---|---|---|---|
| PJ-01 | **Time box.** The project runs in one intensive working day with a 5–6 h window. The day estimate is 17.1 person-hours (PERT) against 15–18 person-hours of capacity ([estimation.md](estimation.md) §4), so some risks may not get their planned depth, or measurement and reporting get squeezed | 4 | 4 | 16 | H |
| PJ-02 | **Teammates' availability to commit their own areas before submission.** Each member must run, review and commit their area from their own account. This depends on their time after the working day, and their fresh set-up hits ENV-01 again | 4 | 4 | 16 | H |
| PJ-03 | **Tool / CI instability.** Possible causes: SonarQube service container start-up or quality-gate time-outs on the GitHub runner; Playwright browser downloads; the ZAP/Java proxy set-up; Xdebug slowing Infection (time-outs); spaces in the local repository path (`Semester 6`) breaking scripts; port clashes on 18080–18085 | 4 | 3 | 12 | H |
| PJ-04 | **Viva knowledge transfer.** Each member must explain every area, including tools they did not run themselves (Infection, k6, ZAP, SonarQube) and the risk-based decisions | 3 | 4 | 12 | H |
| PJ-05 | **Invalid results from shared state or time.** Possible causes: two suites on one instance; a missing reset; BR-02 expectations computed across midnight; `uniqid()`-based ids; retries hiding flaky tests | 3 | 3 | 9 | M |

## 4. Register — response (technique and depth decided by the level)

| ID | Lvl | Technique and depth | Owner | Mitigation / contingency | Status (v1.0) | Residual risk |
|---|---|---|---|---|---|---|
| PR-04 | VH | **State-transition testing** of the booking life-cycle at unit and API level. Transitions: Active→Undone; Undone→undo rejected; Active with a dependent booking→rejected; partly or fully consumed purchase→rejected per A-02. **1-switch sequences**: purchase→consume→undo purchase; purchase→undo→undo; consume→undo consume→undo purchase; undo of a whole transaction. **MC/DC** on L1494, L1505, L1511 and L1523. **100 % branch** of L1487–1546. **Mutation** with no surviving non-equivalent mutant on L1487–1546; tests that document a confirmed open defect are kept in a separate group outside the mutation run, because Infection needs a green suite. **Reconciliation invariant** after every step. **E2E UC-02** through `/stockjournal`. Peer review of the oracles | M1 (unit, UC-02), M2 (API sequences) | Confirm or refute A-02 in session S2, because it decides EC-1. If confirmed, log the defect and triage it: either a fix (candidate: count every later active booking on the same `stock_id`) or a deferral with the workaround "do not undo a purchase after consumption; use an inventory correction" | Open — suspected defect under investigation (A-02, CR-06) | **5 × 5 = 25 VH (unchanged).** DEF-01 (A-02) is fixed and verified (PR #2): UT-BR04-25, API-ST-04, API-XW-03 and UC-02-EXC3 now pass. **DEF-02 (S1) is open**: undoing one of two identical purchases, merged by `CompactStockEntries`, deletes both (SC-10: stock 4 → 6 → 4). DEF-08 can also leave the journal inconsistent. Workaround: do not undo a purchase when another purchase of the same product with the same price, due date and location exists; correct with an inventory correction instead |
| PR-03 | H | **MC/DC** on L130/L132/L137 and L387/L389/L393 (both exact-amount flags, both workflows). **3-value BVA** for SQE Flour Jar (tare 200, net stock 1000): purchase gross 1199.99 / 1200 / 1200.01; consume gross 199.99 / 200 / 200.01. **EP class "gross ≥ tare + stock" on consume**: 1200, 1200.01, 1300 (the abs() class). **Mutation** (MSI target EC-2). **E2E UC-05** weigh-in purchase and consume | M1 (unit), M3 (UC-05) | Fix the expected result for consume with gross ≥ tare + stock before execution (from Grocy's tare-weight documentation; if the docs are silent, record an assumption) | Open — tests planned (CR-05) | **5 × 4 = 20 VH (was 16 H).** DEF-04 is confirmed (S2): a consume with a gross weight above tare + stock still consumes stock (UT-KD-04, API-DT-BR03-C4). DEF-15 (S3): the UI shows no message when the server rejects gross = tare + stock. DEF-34 (S4): misleading message. All other BR-03 rows pass (23 unit rows, 13 API rows, 7 UC-05 flows). Workaround: never weigh in above the current gross weight; check the posted amount in the journal |
| PR-05 | H | **Decision table** over {location given?} × {`stock_entry_id` given?} × {amount ≤ entry / ≤ location total / ≤ product total / > total}. **BVA** of the amount against the selected entry (entry − 0.01, entry, entry + 0.01, all within the product total). **FIFO test** with ≥ 3 entries with different due dates plus one opened entry. **API negatives**: unknown `stock_entry_id`, entry of another product. **E2E UC-04** | M2 | Confirm CR-01 by API first. Always assert both the response and the resulting booking amounts and stock rows | Open — suspected (CR-01) | **5 × 4 = 20 VH (was 16 H).** DEF-03 is confirmed at unit, API and E2E level (UT-KD-02, API-RR-13, UC-04-EXC2: "Removed 3 Pieces" while 2 were booked). FIFO, location and opened-first tests pass. Workaround: never request more than the selected entry holds; check the booking afterwards |
| PR-07 | H | **API negative tests** asserting that error bodies hold only `error_message` (no `error_details`, `stack_trace`, `file` or absolute path) for each error class: 403 (clerk consume), 400 (amount ≤ 0, unknown product, invalid JSON) and 500 (non-numeric amount or product id). **ZAP passive** alerts on the same traffic. The access-matrix run stores the 403 bodies | M2 (API), M3 (ZAP) | Candidate fix: turn off error details for API responses (`addErrorMiddleware(false, true, true)` or a config flag). Test before and after against the baseline | Open — observed once on a 403; cause located (CR-03) | **5 × 3 = 15 H (unchanged).** DEF-05 is confirmed: at least 22 of 95 generated error responses, plus SC-03 (a 403 with a 27-frame stack trace and an absolute path), and EC-6 is not met. The one-line fix (`addErrorMiddleware(GROCY_MODE === 'dev', …)`) is proposed but not applied. Related: DEF-29 (headers, S4) and DEF-36. No in-app workaround: expose the API only on a trusted network |
| PR-02 | H | **MC/DC** for the L157 decision: 5 cases (all true, then each condition false with the others true). The flag-false case runs in a separate PHP process because `GROCY_FEATURE_FLAG_*` are constants (`#[RunInSeparateProcess]`). **Decision table** for the else-if chain. **BVA**: `default_best_before_days` −1 / 0 / 1 and `…_after_freezing` −2 / −1 / 0. **API**: SQE Milk to Fridge (2) vs Freezer (5); SQE Ice Cream to Freezer ⇒ 2999-12-31; location 999 ⇒ error. **Mutation** | M1 (unit), M2 (API) | Compute expected dates at run time; do not run across midnight (PJ-05) | Open — tests planned | **1 × 4 = 4 L (was 12 H).** The BR-02 decision passed exhaustively: 36 API decision-table rows plus X1/X2, 13 unit rows incl. flag-off in a separate process, MC/DC A–D, UC-01-ALT1/ALT2. The surviving mutants on L165/L172/L174 are equivalent. Remaining: DEF-12 (the location is checked only on the default-date path, tracked under PR-13), DEF-18 (keyboard access to "Never overdue"), and the untested midnight/time-zone edge |
| PR-08 | H | **API**: send the identical POST add/consume twice, and once more after a client-side time-out followed by a retry; assert the number of bookings and the stock. **UI**: double click on submit in UC-01/UC-03 | M2 (API), M1 (UC-01) | A product fix needs an idempotency-key design, which is outside the time box. Planning assumption: triage will defer it, with the workaround "check the journal, undo the duplicate" | Open — suspected (A-01) | **5 × 3 = 15 H (was 12 H).** DEF-07 is confirmed (API-DUP-01: 2 bookings, stock 20; API-DUP-02). The UI double submit (UC-01) was not automated. Deferred: the fix needs an idempotency-key design. Workaround: after a retry, check the journal and undo the duplicate |
| PR-01 | H | **3-value BVA** at the lower limit for purchase and consume (−0.01 / 0 / 0.01) and at the upper consume limit: SQE Mouse stock 5 → 4.99 / 5 / 5.01, plus a location-scoped case (Warehouse vs Fridge). **EP invalid classes**: negative, missing, non-numeric. **MC/DC / branch** of L120, L372, L377, L418. **Mutation**: 0 escaped mutants on L120, L372, L418 (EC-2). **API negatives** with a "stock unchanged" assertion. **E2E UC-03** (worked example: consume 7 with stock 6 is rejected) | M1 (unit), M2 (API, UC-03) | — | Open — tests planned | **2 × 5 = 10 H (unchanged).** The limits 0 and the stock hold: 3-value BVA at unit and API level (incl. the dynamic maximum 9.99/10/10.01), 0 escaped mutants on L120/L372/L418, UC-03 worked example. Remaining: DEF-27 (S3: the limit ignores sub-product stock when substitution is on), DEF-13 (S2: a non-numeric amount gives HTTP 500 but no stock change), the UI messages DEF-09/-16/-33, and the entry path DEF-03 (under PR-05) |
| PR-06 | H | **Access-control matrix**: 4 subjects (manager, clerk, no credentials, invalid credentials) × 10 actions = 40 cells (EC-5), including the by-barcode and undo-transaction routes. Every denied write is checked for "stock unchanged". **UI**: the clerk opens `/consume` and submits, which must fail. **E2E UC-06** | M3 (M2 for API cells) | Fix the expected decision of every cell from FR-10 and the roles table before execution | Open — tests planned (CR-07) | **2 × 5 = 10 H (unchanged).** No denied state change succeeded: 19/20 access decisions; every denied write got 401/403 with stock unchanged; Area 2 C8 24/24 and C9 16/16. Open: DEF-14 (pages without a server-side check, S3, AC-12), DEF-19, DEF-30, DEF-31. **Not tested:** the by-barcode add/consume routes (`StockApiController` L162, L328) and the forged-cookie subject, so L stays 2 |
| PR-09 | H | **Failure-and-recovery test** on `perf`: during a scripted burst of purchases and consumes, terminate the PHP server process; in a separate run, make the DB read-only or hold a write lock. Restart, then check the reconciliation invariant and that the API answers. CR-04 is reported whether or not the failure can be reproduced | M3 (M1 for code review) | If the failure cannot be reproduced, record it as residual risk with the code evidence | Open — tests planned (CR-04) | **3 × 5 = 15 H (was 10 H).** DEF-08 is confirmed by fault injection: a failed write leaves an orphan booking and the retry duplicates it; the invariant is violated in 2 of 2 runs. A 2 s lock is absorbed. The process-kill variant (EC-9a) was not run. Deferred under rule 5; the High risk needs the team's explicit acceptance. Workaround: after a 400 containing `SQLSTATE`, reconcile journal and stock before retrying. A W1 orphan can be undone; a W2 orphan has no verified clean-up (rca.md CAPA-03) |
| PR-14 | H | **Compatibility smoke** in each environment: run all migrations, seed, then the worked example. Record `sqlite_version()` in every run report. Run the full white-box suite on both local (3.53.4) and CI (distro). CAPA-01 proposes a version guard ([defect-management.md](defect-management.md) §8) | M1 (CI), all (local) | Workaround documented in [01-setup.md](../01-setup.md) (pin 3.53.4 on Windows) | Mitigated locally (workaround); open for other environments | **3 × 4 = 12 H (unchanged).** Contained locally (SQLite 3.53.4 DLL), and CI is green with the runner's SQLite. The preventive version guard (CAPA-01) is not implemented, and every teammate's fresh set-up in F1 meets ENV-01 again. Workaround: [01-setup.md](../01-setup.md) |
| PR-10 | M | **axe-core** (tags `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`) on `/purchase`, `/consume` and `/stockjournal` in the default, validation-error and success states. **Lighthouse** accessibility. **Keyboard-only walkthrough** of the UC-01/UC-03 tasks. **Fix-and-retest** on one screen (EC-4) | M3 | — | Open — tests planned | **5 × 3 = 15 H (was 9 M).** 16 merged accessibility issues are confirmed (9 found by both tools, 4 by axe only, 3 by Lighthouse only), among them DEF-09/-10/-11 (S2) and DEF-15…-20/-28 (S3). `/consume` is fixed (Lighthouse 54 → 100, axe 11 rules → 0), **but the fix is uncommitted**. `/purchase` (64), `/stockjournal` (70) and `/stockoverview` (70) are unchanged. The keyboard-only W1 task passes (T1). No screen-reader test was done |
| PR-11 | M | **k6** at 5 constant VUs, W1/W2/read mix, with thresholds (EC-3). Reconciliation invariant after the run. The concurrency race is recorded as residual risk | M3 | Results are valid only for the built-in server on this machine; no capacity claim is made | Open — tests planned | **3 × 3 = 9 M (unchanged).** All k6 limits are met (5 VUs: p95 59.1 / 320.0 ms, 0 failures). The bimodal 5-VU behaviour is unexplained: port exhaustion was rejected; antivirus or scheduling is unproven. The write path under load and the concurrent-consume race were not tested (single-process server). No capacity claim is made |
| PR-12 | M | **`composer audit`** and **`yarn audit`** (JSON output); triage how reachable each high/critical advisory is. ZAP passive alerts for vulnerable JS libraries | M3 | Report advisories; upgrades are not made inside the time box unless a trivial patch release exists | Open — tests planned | **2 × 3 = 6 M (was 9 M).** Composer: 114 packages, 0 advisories. Yarn: 48 packages, 1 moderate advisory (moment 2.30.1, CVE-2026-17495), not reachable in Grocy (DEP-01); upgrade to 2.31.0. OWASP Dependency-Check was not run, and 2 VCS-fork PHP packages cannot be matched |
| PR-13 | M | **EP** of the invalid classes generated from the OpenAPI subset: wrong types, missing or extra fields, string booleans, unknown `stock_entry_id`, non-numeric `location_id`, and a purchase with an explicit due date plus `location_id` 999 (the location check at L148 only runs when no due date is given). Assert both the status code and the stored values (`spoiled` in the booking, the effect of `transaction_type`). Sonar security-hotspot review of L868–886 | M2 (M1 for Sonar) | — | Open — tests planned (CR-02, CR-09) | **5 × 3 = 15 H (was 8 M).** 8 confirmed defects are linked to this risk: DEF-12, -13 (S2), DEF-21, -22, -23, -24, -25 (S3) and DEF-34 (S4). Some store invalid values with a stock change (DEF-12, -21, -25), so I rises from 2 to 3. CR-02 and CR-09 are confirmed. Deferred; the proposed remedy is one request-validation step against the OpenAPI contract ([pareto.md §4](../defects/pareto.md)) |
| PR-15 | L | **Smoke**: `GET /api/stock/products/{id}` is the oracle in most API tests; one check that a spoiled consume stores `spoiled = 1` in the booking | M2 | — | Open — covered as oracle | **1 × 3 = 3 L (unchanged).** `stock_amount` agreed with the stock rows in every read-back of every suite; the spoiled flag is stored (UT-FR07-01, UC-04-ALT2). DEF-35 (S4: `/entries` answers 200 [] for an unknown product). Wrong amounts after an undo are counted under PR-04 |
| PJ-01 | H | — | Coordinator | Work in risk order (VH/H first). Hour-level sessions with control points at 01:30, 03:30, 04:30 and 05:15. Pre-agreed de-scope order ([test-plan.md §9.3](test-plan.md#93-de-scope-order-time-box-contingency)). Viva prep and the final metric fill are planned into the follow-up. Trigger: > 30 min behind at a control point | Open — active (day in progress) | **1 × 4 = 4 L (was 16 H): closed for the working day.** All working-day tasks were done at T0 + 2:25 (13:45–16:10), with no de-scope step |
| PJ-02 | H | — | Each member; coordinator tracks | Each area folder runs with one documented command. Commit checklist ([test-plan.md §9.2](test-plan.md#92-follow-up-after-the-working-day)). Deadline F1: not fixed at the time of writing. If a member cannot commit, the completion report says so plainly; no work is re-attributed | Open | **4 × 4 = 16 H (unchanged, open).** Still uncommitted at CP-3: `tests/team/api/`, the UC-03…UC-06 specs, `area2-api.yml`, `area3-quality.yml`, the Area 2/3 docs and evidence, and the `/consume` fix. Without F1 they appear neither in the owners' history nor in CI. Deadline F1: not fixed at the time of writing |
| PJ-03 | H | — | M1 (CI), M3 (ZAP/k6) | Pinned tool versions ([test-plan.md §7](test-plan.md#7-environment)). `sonar-baseline.yml` (manual dispatch) is the fallback evidence. Explicit time-outs; paths always quoted; fixed port plan. A tool failure triggers the suspension rules (test-plan §12) | Open | **3 × 3 = 9 M (was 12 H).** Seven tool problems occurred and all were resolved: ENV-01, the Sonar tsconfig difference, the Infection space-in-path and HTML-reporter faults, the k6 runner encoding crash, ZAP attempts 1–2, and the Playwright toast selector. The full CI gate is green (run 46254966341). Remaining: fresh set-ups on other machines in F1 |
| PJ-04 | H | — | All | A backup owner per area (test-plan §6). The F3 walkthrough. Each member runs the other areas' suites once. A question bank per area | Open | **5 × 4 = 20 VH (was 12 H).** The AI agent produced the work in 2 h 25 min, with ≈ 20 min of human involvement. No member has yet run or studied the areas. Mitigation: the viva notes in `docs/sqe/viva/`, the F3 walkthrough, and each member's check recorded in [ai-use-record.md](../ai-use-record.md) |
| PJ-05 | M | — | All | One instance per suite; reset before each suite; unique data per test where state accumulates; no BR-02 run between 23:50 and 00:10; retries = 0 in measured runs, with flaky tests listed | Open | **2 × 3 = 6 M (was 9 M).** Reset before every test (API, E2E) or run (k6, audits); retries 0; 0 flaky tests. The one contaminated measurement (k6 attempt 2, on a shared machine) was detected and repeated on an idle machine. One test defect (the E2E toast selector) was found and fixed |

**Reconciliation invariant** (the oracle shared by PR-04, PR-09 and PR-11). For every seeded product,
the sum of `stock.amount` equals the sum of `stock_log.amount` over bookings with `undone = 0` and
`transaction_type` in {`purchase`, `consume`, `inventory-correction`}. The invariant is valid only
for sequences made of W1, W2 and undo; it does not hold after stock edits or transfers, so tests
that check it must not use those.

## 5. Risk matrix (5 × 5)

Cell = score, level and the risk IDs placed there.

| Likelihood ↓ / Impact → | 1 Negligible | 2 Minor | 3 Moderate | 4 Major | 5 Severe |
|---|---|---|---|---|---|
| **5 Almost certain** | 5 M | 10 H | 15 H: **PR-07** | 20 VH | 25 VH: **PR-04** |
| **4 Likely** | 4 L | 8 M: **PR-13** | 12 H: **PR-08, PJ-03** | 16 H: **PR-03, PR-05, PJ-01, PJ-02** | 20 VH |
| **3 Possible** | 3 L | 6 M | 9 M: **PR-10, PR-11, PR-12, PJ-05** | 12 H: **PR-02, PR-14, PJ-04** | 15 H |
| **2 Unlikely** | 2 L | 4 L | 6 M | 8 M | 10 H: **PR-01, PR-06, PR-09** |
| **1 Rare** | 1 L | 2 L | 3 L: **PR-15** | 4 L | 5 M |

**Summary v1.0:** 20 risks (15 product, 5 project).

| Level | Count | IDs |
|---|---|---|
| Very high | 1 | PR-04 |
| High | 13 | PR-01, PR-02, PR-03, PR-05, PR-06, PR-07, PR-08, PR-09, PR-14, PJ-01, PJ-02, PJ-03, PJ-04 |
| Medium | 5 | PR-10, PR-11, PR-12, PR-13, PJ-05 |
| Low | 1 | PR-15 |

Most product risks are High because the selection was risk-driven: the register lists what can
go wrong in W1/W2, and the code reading in §2 raised several likelihoods. The 9 High product risks
are ranked by score for scheduling: PR-03 / PR-05 (16) → PR-07 (15) → PR-02 / PR-08 / PR-14 (12) →
PR-01 / PR-06 / PR-09 (10).

## 6. Residual risk after testing (v1.1)

Re-scored at CP-3 (2026-11-29 16:10) on the scales of §1, after all area runs and the DEF-01 fix (PR #2).
Rule used: a **confirmed open defect** sets L = 5 ("already observed"). An exhaustively passing rule lowers L. A
defect whose trigger is still a rare condition (a storage fault) raises L only to 3. I changes only when the
observed effect is worse than assumed (PR-13). Each row's reason and workaround are in the last column of §4.
The consolidated defects are in [defect-log.md](../defects/defect-log.md).

| ID | v1.0 L × I = score (level) | After testing L × I = score (level) | Change | Main evidence |
|---|---|---|---|---|
| PR-04 | 5 × 5 = 25 VH | 5 × 5 = **25 VH** | = | DEF-01 fixed; **DEF-02 (S1) open** |
| PR-03 | 4 × 4 = 16 H | 5 × 4 = **20 VH** | ↑ | DEF-04 (S2) |
| PR-05 | 4 × 4 = 16 H | 5 × 4 = **20 VH** | ↑ | DEF-03 (S2) |
| PR-07 | 5 × 3 = 15 H | 5 × 3 = **15 H** | = | DEF-05 (S2), EC-6 not met |
| PR-02 | 3 × 4 = 12 H | 1 × 4 = **4 L** | ↓ | BR-02 passed exhaustively |
| PR-08 | 4 × 3 = 12 H | 5 × 3 = **15 H** | ↑ | DEF-07 (S2) |
| PR-14 | 3 × 4 = 12 H | 3 × 4 = **12 H** | = | contained locally; guard not built |
| PR-01 | 2 × 5 = 10 H | 2 × 5 = **10 H** | = | limits hold; DEF-27 (S3) on the substitution path |
| PR-06 | 2 × 5 = 10 H | 2 × 5 = **10 H** | = | no state-changing allow; by-barcode routes untested |
| PR-09 | 2 × 5 = 10 H | 3 × 5 = **15 H** | ↑ | DEF-08 (S2) by fault injection |
| PR-10 | 3 × 3 = 9 M | 5 × 3 = **15 H** | ↑ | 16 a11y issues; `/consume` fix uncommitted |
| PR-11 | 3 × 3 = 9 M | 3 × 3 = **9 M** | = | k6 limits met; read only |
| PR-12 | 3 × 3 = 9 M | 2 × 3 = **6 M** | ↓ | 0 critical/high advisories |
| PR-13 | 4 × 2 = 8 M | 5 × 3 = **15 H** | ↑ | 8 validation defects (2 S2) |
| PR-15 | 1 × 3 = 3 L | 1 × 3 = **3 L** | = | oracle consistent; DEF-35 (S4) |
| PJ-01 | 4 × 4 = 16 H | 1 × 4 = **4 L** | ↓ | day finished at T0 + 2:25 |
| PJ-02 | 4 × 4 = 16 H | 4 × 4 = **16 H** | = | Area 2/3 work uncommitted |
| PJ-03 | 4 × 3 = 12 H | 3 × 3 = **9 M** | ↓ | 7 tool problems, all resolved |
| PJ-04 | 3 × 4 = 12 H | 5 × 4 = **20 VH** | ↑ | ≈ 20 min of human involvement so far |
| PJ-05 | 3 × 3 = 9 M | 2 × 3 = **6 M** | ↓ | reset per test, retries 0, 0 flaky |
| *PR-16 (proposed)* | — | 5 × 3 = *15 H* | new | API error contract / robustness: DEF-24, DEF-26 (a mistyped call answers an empty 200), DEF-36. Proposed in [defect-log.md §6](../defects/defect-log.md); **not added to the counts below until the team agrees** |

**Matrix after testing** (the 20 registered risks):

| Likelihood ↓ / Impact → | 1 Negligible | 2 Minor | 3 Moderate | 4 Major | 5 Severe |
|---|---|---|---|---|---|
| **5 Almost certain** | | | 15 H: **PR-07, PR-08, PR-10, PR-13** | 20 VH: **PR-03, PR-05, PJ-04** | 25 VH: **PR-04** |
| **4 Likely** | | | | 16 H: **PJ-02** | |
| **3 Possible** | | | 9 M: **PR-11, PJ-03** | 12 H: **PR-14** | 15 H: **PR-09** |
| **2 Unlikely** | | | 6 M: **PR-12, PJ-05** | | 10 H: **PR-01, PR-06** |
| **1 Rare** | | | 3 L: **PR-15** | 4 L: **PR-02, PJ-01** | |

| Level | v1.0 | After testing | IDs after testing |
|---|---|---|---|
| Very high | 1 | **4** | PR-03, PR-04, PR-05, PJ-04 |
| High | 13 | **9** | PR-01, PR-06, PR-07, PR-08, PR-09, PR-10, PR-13, PR-14, PJ-02 |
| Medium | 5 | **4** | PR-11, PR-12, PJ-03, PJ-05 |
| Low | 1 | **3** | PR-02, PR-15, PJ-01 |

**Reading.** Testing did not lower the product risk; it made it concrete. Six product risks rose because open
defects confirmed them: PR-03 and PR-05 (to VH), and PR-08, PR-09, PR-10 and PR-13 (within or into H). PR-04
keeps its score: DEF-01 is fixed, but DEF-02 is an open S1 on the same rule. Only PR-02 (BR-02) and PR-12 went
down.
On the project side, the time-box risk disappeared (PJ-01). The knowledge-transfer risk took its place (PJ-04 →
VH): the work was fast because an agent did it, so the members still have to learn it.

## 7. Change history of this register

| Version | Date | Change | By |
|---|---|---|---|
| 1.0 | 2026-11-29 | Initial identification, analysis and response (15 product + 5 project risks), CR-01…CR-09 from code reading | Test management (shared) |
| 1.1 | 2026-11-29, after CP-3 | Residual risk after testing per risk (§4 last column); re-score table, matrix and level counts (§6); PR-16 proposed; PJ-02 deadline marked as not fixed. §1–§5 unchanged | Coordinator (AI agent for M1 23I-0053) |
