# Root-cause analysis — the two most important major defects

| Item | Value |
|---|---|
| Version | 1.0 — 2026-11-29 |
| Defects | **RCA-01 → DEF-01** undo of a partly consumed purchase (A-02; sources D-A1-01, D-A2-08, D-UC-01). **RCA-02 → DEF-08** bookings are not atomic (D-PERF-01). Both are from the [defect log](defect-log.md) |
| Why these two | DEF-01 is the S1 on the only Very-high risk (PR-04, score 25) and is being fixed in this project. DEF-08 is the major defect whose root cause sits in the same service layer, and its fix needs a design change (triage rule 5), so it needs a CAPA instead of a quick patch. `data-integrity` and `reliability` together lead the severity-weighted Pareto ([pareto.md](pareto.md)), which triggers RCA under [defect-management.md §6](../test-management/defect-management.md) |
| Method | [defect-management.md §6–7](../test-management/defect-management.md): 5 Whys (each answer marked **fact**, with evidence, or **hypothesis**, with how to check it), Ishikawa with the six project categories, one primary cause category, then a CAPA record. Mermaid has no fishbone type, so each fishbone is a `flowchart LR`: causes → category node → effect |
| Code references | Baseline `fe207d6` (= upstream `146f73a`), identical to `services/StockService.php` on `main` |
| CAPA numbering | CAPA-01 is ENV-01 (defect-management.md §8). These records use **CAPA-02** (DEF-01) and **CAPA-03** (DEF-08) and are meant to be copied into that register |

---

## RCA-01 — DEF-01: undo of a partly consumed purchase is accepted

### 1. Problem statement

**What:** `StockService::UndoBooking` accepts the undo of a purchase booking whose stock entry was already
partly consumed. It deletes the remaining stock row and leaves the consume booking active.
**Where:** W1 + W2, via the service, the API (`POST /api/stock/bookings/{id}/undo`) and the UI (`/stockjournal`).
**When:** whenever a later booking on the same stock entry has no `correlation_id`, which is the case for every plain consume.
**How much:** purchase 10, consume 4, undo the purchase → stock **0** while the active journal sums to **−4**. A
later undo of the consume creates 4 units from nothing. The failure is silent (HTTP 204 / "Booking successfully undone").

### 2. Evidence

| Level | Test | Observation | Evidence |
|---|---|---|---|
| Unit | UT-KD-01 `KnownDefectTest::undoPurchaseAfterPartialConsumeMustBeRefused` | before `stock=6 journal_balance=6` → after `stock=0 journal_balance=-4`; `UndoBooking` returned normally | [defect-probe.txt](../evidence/area1/defect-probe.txt), [known-defect-tests.txt](../evidence/area1/known-defect-tests.txt) ("Failed asserting that 0.0 is identical to -4.0") |
| API | API-ST-04, API-XW-03 (`@defect("D-A2-08")`, xfail strict) | `undo allowed (204); stock now 0.0`; `stock_amount=0.0 but active bookings sum to -4.0` | [runxfail-handwritten.txt](../evidence/area2/defect-details/runxfail-handwritten.txt) |
| API (control) | API-ST-05 (passes) | the guard *does* refuse an undo when the later booking is a stock edit, which carries a correlation id | [../area2/api-testing.md §4](../area2/api-testing.md) |
| E2E | UC-02-EXC3 (`test.fail()`) | `purchase booking undone=1, stock_amount=0, consume booking 4 undone=0` | [junit-e2e.xml](../evidence/e2e/junit-e2e.xml), [screenshot](../evidence/e2e/screenshots/UC-02-EXC3_D-UC-01_undo-after-consume.png) |
| E2E (control) | UC-02-EXC2 (passes) | the undo is refused when the entry was transferred (correlated booking) | [../usecases/automation.md](../usecases/automation.md) |
| Mutation | custom mutator `DependentBookingFilterRemoval` v2 on L1505 | turning the predicate into "any later active booking on the stock entry" is the proposed fix; the mutant is killed by UT-BR04-19 | [../area1/mutation.md §2, §5](../area1/mutation.md) |

### 3. The code (baseline `services/StockService.php`)

```php
// L1494-1503: a booking that has a correlation_id is undone together with its correlated group, then return
// L1505: the dependency guard
$hasSubsequentBookings = $this->DB->stock_log()->where(
    'stock_id = :1 AND id != :2 AND (correlation_id IS NOT NULL OR correlation_id != :3) AND id > :2 AND undone = 0',
    $logRow->stock_id, $logRow->id, $logRow->correlation_id)->count() > 0;
// L1511-1521: purchase (or positive inventory correction) -> delete EVERY stock row of the stock_id, mark undone
if ($logRow->transaction_type === self::TRANSACTION_TYPE_PURCHASE || (... INVENTORY_CORRECTION && $logRow->amount > 0))
{
    $stockRows = $this->DB->stock()->where('stock_id', $logRow->stock_id);   // L1514
    $stockRows->delete();                                                     // L1515
```

For a purchase, `:3` (its `correlation_id`) is NULL. In SQL, `correlation_id != NULL` is UNKNOWN for every row, so
the parenthesis is TRUE only when `correlation_id IS NOT NULL`. In `StockService` only stock edits (L547, L588) and
transfers (L1384–L1450) write a `correlation_id`. The consume rows written at L449–466 and L485–502 have none. So a
later consume is never counted as dependent, the guard passes, and L1514–1515 delete the rest of the entry.

### 4. 5 Whys

| # | Why? | Answer | Fact / hypothesis |
|---|---|---|---|
| 1 | Why do stock (0) and the active journal (−4) disagree after the undo? | `UndoBooking` accepted the undo of the purchase, deleted the remaining stock row (6 units) and set the purchase to `undone=1`, but the consume booking (−4) stayed active | **Fact**: defect-probe.txt (journal before/after), API-XW-03, UC-02-EXC3 |
| 2 | Why was the undo accepted? | The guard at L1505 counted 0 dependent bookings, although the consume booking is later, active and on the same `stock_id` | **Fact**: code. The same guard refuses correlated dependants (API-ST-05, UC-02-EXC2, UT-BR04-06 pass), so the guard runs but misses consumes |
| 3 | Why did the guard count 0? | SQL three-valued logic: with `:3` = NULL the condition reduces to `correlation_id IS NOT NULL`. Consume bookings are written without a correlation id, so they never match | **Fact**: code (L1505; correlation ids only at L547/L588/L1384–1450). The mutation analysis confirms it: replacing the condition by a tautology (`DependentBookingFilterRemoval` v2) is "the fix for D-A1-01" (mutation.md §2, §5) |
| 4 | Why was the guard written so that uncorrelated bookings drop out? | **H1:** the intent was to skip only bookings of the *same* correlation group, which the code just above (L1494–1503) undoes together. The `IS NOT NULL` / `!= NULL` form does not express that once `:3` is NULL. The whole-row delete at L1514–1515 is safe only if the guard works, so a missing check becomes data loss | **Hypothesis H1**. The upstream history is not in this repository (baseline = one snapshot commit `fe207d6`), so the intent cannot be confirmed. The fix candidate on branch `fix/undo-dependent-bookings` implements this H1 reading |
| 5 | Why was this not found before release? | The expected behaviour of "undo after partial consume" is not specified: BR-04 says nothing about *which* later bookings count as dependent, and the team had to record assumption A-02. Grocy has no upstream test suite, so the 1-switch sequence purchase → consume → undo purchase was never executed against an oracle that compares stock with the journal | **Fact**: [00-test-basis.md](../00-test-basis.md) §6 (A-02) and §7 ("Grocy has no upstream test suite") |

**Root cause (primary category: Method).** The undo guard is a hand-written SQL predicate over a nullable
column. Its NULL semantics were never tested, because there was no state-transition test of the sequence
"create stock → consume part of it → undo the creating booking". Since the undo deletes the whole entry, the gap
corrupts the shared record. **Contributing (Requirements):** the dependent-booking rule for consumes is unspecified (A-02).

### 5. Fishbone (Ishikawa)

```mermaid
flowchart LR
    M1["No upstream test of purchase, consume, undo purchase"] --> M
    M2["Guard is hand-written SQL on a nullable column, NULL logic not reviewed"] --> M
    M3["Undo deletes the whole stock row instead of subtracting its amount (L1514-1515)"] --> M
    E1["SQL three-valued logic: x != NULL is UNKNOWN, row dropped by WHERE"] --> ME
    E2["Seen on SQLite 3.53.4; standard SQL semantics, so not version-specific"] --> ME
    D1["Consume bookings carry correlation_id NULL"] --> MD
    D2["Purchase bookings carry correlation_id NULL, so :3 is NULL"] --> MD
    D3["Only transfers and stock edits set a correlation_id"] --> MD
    P1["H1: author expected a NULL-safe comparison"] --> P
    P2["Dependent-booking idea modelled on transfers only"] --> P
    S1["Grocy reports success and never compares stock with journal"] --> S
    S2["Journal still looks plausible: purchase undone, consume active"] --> S
    R1["Undo after partial consume not specified, assumption A-02"] --> R
    R2["BR-04 does not define which later bookings are dependent"] --> R
    M["Method"] --> X
    ME["Machine / Environment"] --> X
    MD["Material / Data"] --> X
    P["People"] --> X
    S["Measurement"] --> X
    R["Requirements"] --> X
    X(("DEF-01: undo of a partly consumed purchase accepted, stock 0 vs journal -4"))
```

Primary cause: **Method** (M1, M2, M3). Contributing: **Requirements** (R1, R2) and **Material/Data** (D1–D3).
P1 and P2 are hypotheses (H1). The Machine/Environment branch was checked and excluded: the behaviour follows from
standard SQL, not from the SQLite version (the defect probe ran on 3.53.4; ENV-01 is a different defect).

### 6. Verified root cause

The cause is verified on three independent paths:

1. code reading of L1505, plus the fact that only correlated booking types write a `correlation_id`;
2. the positive control: the same guard refuses correlated dependants (API-ST-05, UC-02-EXC2, UT-BR04-06/-24 pass)
   but not consumes (UT-KD-01, API-ST-04, API-XW-03, UC-02-EXC3 fail), on every test level;
3. the mutation analysis: the predicate changed to "any later active booking" is exactly the fix that makes the
   expected behaviour hold (mutation.md §5).

### 7. CAPA-02 (DEF-01)

| Field | Content |
|---|---|
| Linked | DEF-01 (D-A1-01, D-A2-08, D-UC-01), RCA-01, risk PR-04, BR-04, FR-09, A-02 |
| Containment (now) | Until the fix is merged, do not undo a purchase after part of it was consumed; correct with an inventory correction instead (risk-register PR-04 contingency) |
| Corrective action | In `UndoBooking`, when the booking created the stock entry (purchase or positive inventory correction), count **every later active booking on the same `stock_id`** as dependent, except bookings of the same correlation group, which L1494–1503 already undo together. Other booking types keep the current rule. This is the smallest change and stays in one method (triage rule 4). It is in progress on branch `fix/undo-dependent-bookings`: test-first commit `506fd5d` adds UT-BR04-25, which fails until the code change lands. The code change itself was still uncommitted when this RCA was written |
| Owner / due | M1 (unit, UC-02) with M2 (API sequences), the PR-04 owners. Before the final run (P1) |
| **Verification: tests that must flip from expected-fail to pass** | **Unit:** UT-KD-01 (group `known-defect`) moves into the default suite as UT-BR04-25 and must pass. Add MC/DC pairs for the new condition (purchase vs. positive vs. negative inventory correction). **API:** API-ST-04 (`test_state_transitions.py::test_purchase_with_dependent_consume_cannot_be_undone`) and API-XW-03 (`test_duplicates_and_crossflow.py::test_undo_purchase_after_partial_consume_keeps_journal_consistent`) are `xfail(strict=True)` with `@defect("D-A2-08")`. After the fix they XPASS, which strict mode reports as a failure, so the fix PR must remove both markers and the `D-A2-08` entry in `tests/team/api/known_defects.yaml`. On `main` they were still present at the time of writing. **E2E:** UC-02-EXC3 (`member1-23I-0053/uc02.spec.ts`) must pass without `test.fail()` |
| Verification: regression that must stay green | Whole unit suite (118 default tests in the last run, [testdox.txt](../evidence/area1/testdox.txt)), especially UT-BR04-06/-07/-24 (correlated dependants) and UT-MK-07…11. API-ST-01/02/03/05/06/07/08, API-XW-04/05. UC-02-MAIN, ALT1–3, EXC1, EXC2. Coverage gate (100 % statements and branches of the business-rule code, EC-1a). Mutation re-run with MSI ≥ 80 % (EC-2): the custom mutator is no longer applicable to the changed line and must be re-pointed or retired. UT-BR04-19 changes its message only under the broad "every later booking" variant (mutation.md §5); with the narrower rule above it should stay unchanged (code reading). If its message does change, handle it as a test defect (triage rule 1), confirmed by a second member, never as "test adjusted to the product" |
| Verification: data check | On a freshly reset instance, the reconciliation invariant ([risk-register.md §4](../test-management/risk-register.md)) holds after every UC-02 and API-XW sequence (defect-management.md §4 step 3) |
| Verified by | A member other than the fixer (required for S1/S2, defect-management.md §1.2) |
| Effectiveness check | EC-1b query no longer lists DEF-01; CI is red on the test-first commit and green after the fix; no reopen in the final run (M4.1). Re-run SC-10 to show whether DEF-02 is still open: by code reading it is not fixed by this change |
| Preventive actions | (1) **State-transition coverage rule:** for every stock-creating booking type, add a 1-switch test "create → any later booking on the same entry → undo the creator", asserting the reconciliation invariant. This is row T11 of the unit state table, extended to every type. (2) **Review checklist item:** every SQL predicate that compares a nullable column with a parameter that can be NULL must use `IS` / `IS NOT` / `COALESCE`; search StockService for further `!= :n` on nullable columns. (3) Keep a business-rule mutator on the dependency guard in the Infection config, so a regression of the rule is detected (EC-2). (4) Assert "stock = active journal" after every state-changing test in unit, API and E2E (the unit suite already checks `journalBalance() == stockAmount()`). (5) Offer the fix and test upstream (P3 rule: only with the team's agreement) |
| Status | Containment documented; corrective in progress; preventive proposed |

---

## RCA-02 — DEF-08: purchase/consume bookings are not atomic

### 1. Problem statement

**What:** when the `stock` write of a purchase or consume fails, the `stock_log` booking written just before stays
committed, and the client receives HTTP 400. A normal retry then adds a second booking.
**Where:** `StockService::AddProduct` and `ConsumeProduct`, reached by W1/W2 through the API and the UI.
**When:** any failure between the two statements: full disk, read-only file, I/O error, lock time-out, constraint, PHP fatal error.
**How much:** W1 purchase 3 + retry → stock 3 but two active purchases (journal +6 vs stock 3). W2 consume 2 of 5 +
retry → stock 3 but journal net 1. The stock amount itself stays correct.

### 2. Evidence

| Test (`tests/team/performance/recovery/test_storage_failure_recovery.py`) | Result | What the persisted state showed | Evidence |
|---|---|---|---|
| `test_w1_purchase_storage_failure_is_atomic_and_retry_is_clean` | XFAIL (strict) | "failed purchase left a stock_log booking" | [runxfail-detail.txt](../evidence/area3/performance/recovery/runxfail-detail.txt) |
| `test_w1_purchase_storage_failure_observed_behaviour` | PASS | failure → 400 `SQLSTATE[23000] … storage unavailable`; `stock_rows: []`, `stock_log_rows: [purchase 3]` (orphan); after the retry 2 active purchases, stock 3 | [w1_observed_run.json](../evidence/area3/performance/recovery/w1_observed_run.json) |
| (clean-up step of the W1 test) | PASS | undoing the orphan (HTTP 204) gives journal 3 = stock 3 | [w1_observed_cleanup.json](../evidence/area3/performance/recovery/w1_observed_cleanup.json) |
| `test_w2_consume_storage_failure_is_atomic_and_retry_is_clean` | XFAIL (strict) | "failed consume left a stock_log booking" | runxfail-detail.txt |
| `test_w2_consume_storage_failure_observed_behaviour` | PASS | 400; stock row unchanged (5) but consume −2 committed; after the retry stock 3, two consume bookings | [w2_observed_run.json](../evidence/area3/performance/recovery/w2_observed_run.json) |
| `test_transient_lock_is_absorbed_without_duplicates` (control) | PASS | a 2 s exclusive lock is absorbed by the busy timeout: HTTP 200 after 2.14 s, exactly 1 booking, no orphan | [pytest-output.txt](../evidence/area3/performance/recovery/pytest-output.txt) (3 passed, 2 xfailed) |

Code-review observation CR-04 ([risk-register.md §2](../test-management/risk-register.md)) predicted this before execution.
Area 2 recorded the same observation (W-06) but could not provoke it through the API.

### 3. The code (baseline `services/StockService.php`)

```php
// AddProduct, single-entry branch
$logRow = $this->DB->stock_log()->createRow([... 'stock_id' => $stockId, 'transaction_type' => $transactionType, ...]);
$logRow->save();                                   // L263  auto-committed
$stockRow = $this->DB->stock()->createRow([... 'stock_id' => $stockId, ...]);
$stockRow->save();                                 // L276  fails -> L263 is NOT rolled back
...
$this->CompactStockEntries($productId);            // L297  opens its OWN transaction per split group (L1793)

// ConsumeProduct, FIFO loop (L428-511)
$logRow->save();        $stockEntry->delete();     // L467 -> L469  (whole entry)
$logRow->save();        $stockEntry->update([...]);// L503 -> L505  (split entry)
```

`beginTransaction()` appears only in `MergeProducts` (L1702) and `CompactStockEntries` (L1793). The API action
catches the exception (`catch (\Exception $ex)` at `StockApiController.php:156`) and returns a 400 with the raw
PDO text (DEF-05), without any compensation.

### 4. 5 Whys

| # | Why? | Answer | Fact / hypothesis |
|---|---|---|---|
| 1 | Why do journal and stock disagree after a failed purchase and its retry? | The failed request left a committed purchase booking without a stock row (an orphan), and the retry added a second, complete booking | **Fact**: w1_observed_run.json (`orphan_purchase_bookings`, then 2 active purchases vs stock 3) |
| 2 | Why did a failed request leave a booking? | `AddProduct` saves the `stock_log` row (L263) before the `stock` row (L276); the injected fault hit the second statement after the first had been committed. Consume writes in the same order (L467→L469, L503→L505) | **Fact**: code; during the fault, `stock_log_rows` is non-empty and `stock_rows` is empty |
| 3 | Why was the first row not rolled back? | No transaction surrounds the two statements: each LessQL `save()` runs in SQLite autocommit, and the controller's `catch` only converts the exception into HTTP 400 | **Fact**: code (no `beginTransaction` in AddProduct/ConsumeProduct/UndoBooking; `StockApiController.php:156`) |
| 4 | Why is there no transaction around a booking? | The service treats a booking as a sequence of independent row saves and uses transactions only for bulk maintenance (MergeProducts, CompactStockEntries). Adding one is not a one-line change: `AddProduct` calls `CompactStockEntries` (L297), which opens its own transaction (L1793), and PDO cannot nest transactions (a second `beginTransaction()` throws) | **Fact**: code. That the design intent was "each save succeeds or the request is just retried" is a **hypothesis** (no upstream design document) |
| 5 | Why was it not detected before? | A partial write shows up only under fault injection. Functional tests on a healthy database always pass both statements, Grocy has no upstream test suite, and our API suite could not provoke it (found-area2.md, observation CR-04). Only the dedicated recovery test with a storage-fault double exposed it | **Fact**: recovery tests; [00-test-basis.md §7](../00-test-basis.md); found-area2.md |

**Root cause (primary category: Method).** A booking (journal row + stock row(s) of one transaction id) is not
implemented as one atomic unit of work, so any failure between its statements commits half a booking.
**Contributing (Requirements):** FR-01 and FR-05 state the outcome but no atomicity or idempotency requirement,
and A-01 had to be assumed. **Contributing (People):** clients retry after an error, which turns the orphan into
a duplicate (DEF-07).

### 5. Fishbone (Ishikawa)

```mermaid
flowchart LR
    M1["No unit of work: each save auto-commits (L263, L276, L467, L469, L503, L505)"] --> M
    M2["Transactions only in MergeProducts L1702 and CompactStockEntries L1793"] --> M
    M3["No fault-injection or crash tests upstream"] --> M
    E1["SQLite autocommit per statement"] --> ME
    E2["Storage faults: disk full, read-only file, I/O error, lock time-out"] --> ME
    E3["60 s busy timeout absorbs short locks only (control test passed)"] --> ME
    D1["Shared record is stored twice: stock_log journal and stock rows"] --> MD
    D2["CompactStockEntries opens a nested transaction after AddProduct"] --> MD
    D3["New uniqid transaction id per request, so a retry is a new booking"] --> MD
    P1["Hypothesis: authors assumed a save never fails mid-booking"] --> P
    P2["Clients and users retry after an error, assumption A-01"] --> P
    S1["HTTP 400 says failed while a booking was committed"] --> S
    S2["Functional and API suites cannot provoke a partial write"] --> S
    S3["Error text is a raw SQLSTATE (DEF-05), no consistency check"] --> S
    R1["FR-01 and FR-05 state no atomicity requirement"] --> R
    R2["No idempotency rule in the API spec, assumption A-01"] --> R
    M["Method"] --> X
    ME["Machine / Environment"] --> X
    MD["Material / Data"] --> X
    P["People"] --> X
    S["Measurement"] --> X
    R["Requirements"] --> X
    X(("DEF-08: failed booking leaves an orphan, retry duplicates it"))
```

Primary cause: **Method** (M1, M2). Machine/Environment (E1, E2) supplies the trigger, not the cause: a full
disk or an I/O error is normal operating risk, and an atomic booking would survive it. **Material/Data** D2 explains
why the fix is a design change (triage rule 5) and not a local patch.

### 6. Verified root cause

The fault-injecting test double lets the *second* statement fail on demand. The persisted state then shows the
first statement committed (W1 and W2). The control test, where the whole statement only waits for a lock and
nothing fails in between, shows no partial write. Code reading confirms that no transaction exists on these
paths. The root cause is therefore verified by experiment, not only inferred.

### 7. CAPA-03 (DEF-08)

| Field | Content |
|---|---|
| Linked | DEF-08 (D-PERF-01), RCA-02, risk PR-09 (CR-04), FR-01, FR-05, FR-09; related DEF-07 (idempotency) and DEF-05 (raw SQLSTATE) |
| Containment (now) | **W1:** undo the orphan purchase booking (verified, w1_observed_cleanup.json: journal 3 = stock 3 again). **W2:** there is **no verified clean-up**. By code reading, undoing an orphan consume would *add* the amount back to stock (UndoBooking L1526–1539 creates a stock row), so it does not restore consistency. Until the fix: after any 400 whose text contains `SQLSTATE`, compare the journal with the stock (reconciliation SQL, risk-register §4) before retrying |
| Corrective action (deferred, triage rule 5) | Make every booking one transaction: `$db = DatabaseService::GetInstance()->GetDbConnectionRaw(); $db->beginTransaction(); try { …all stock_log + stock writes of the transaction id… ; $db->commit(); } catch (\Throwable $ex) { $db->rollBack(); throw $ex; }` in `AddProduct` (L182–299), `ConsumeProduct` (L401–519) and `UndoBooking`. `CompactStockEntries` must not open a nested transaction: call it after the commit, or let it skip `beginTransaction()` when `inTransaction()` is true. Side effects such as the label-printer webhook (AddProduct L225–241, L278–294; see O-A1-03) run only after the commit |
| Owner / due | M3 (recovery tests) with M1 (code review), the PR-09 owners. Due «TBD»: deferred by rule 5; because PR-09 is High, the deferral needs the team's explicit acceptance in the completion report |
| **Verification: tests that must flip** | `test_w1_purchase_storage_failure_is_atomic_and_retry_is_clean` and `test_w2_consume_storage_failure_is_atomic_and_retry_is_clean` go from XFAIL (strict) to PASS; remove their `xfail(strict=True, reason="D-PERF-01 …")` markers in the fix. The two `*_observed_behaviour` tests pin the defective behaviour by design, so they will fail after the fix and are retired in the same change. This is documented in performance.md §3.1 and is not "adjusting a test to the product" |
| Verification: regression | `test_transient_lock_is_absorbed_without_duplicates` still passes; the unit suite (100 % branch coverage of AddProduct/ConsumeProduct/UndoBooking, EC-1a) and the API and E2E suites stay green; k6 R1–R4 rerun with the reconciliation invariant afterwards (EC-3c). Add the process-kill variant planned for PR-09 / EC-9 (kill the PHP server during a write burst, restart, measure recovery time, check the invariant), because the evidence contains only the storage-fault and lock variants |
| Effectiveness check | 0 orphan bookings and journal net = stock after the retry in both fault runs; EC-9(b) = 0 invariant violations; no reopen (M4.1) |
| Preventive actions | (1) **Design rule:** every public state-changing `StockService` method is one unit of work; add it to the review checklist and flag `->save()` / `->update()` / `->delete()` outside a transaction in review. (2) Keep the fault-injection recovery tests in CI, so a new write path without a transaction fails. (3) Make client retries safe: idempotency key (DEF-07). (4) Return a generic message instead of raw PDO text (DEF-05), and log the details server-side. (5) A detective control for operators: run the reconciliation invariant SQL periodically and alert on any product that violates it |
| Status | Containment documented (W1 only); corrective proposed / deferred; preventive proposed |
