# Defects found by Area 1 (white-box unit testing and mutation analysis)

Owner: Member 1 (23I-0053). System under test: Grocy 4.7.1, `services/StockService.php`.
All defects were reproduced on 2026-11-29 at **unit level** (direct service calls on a freshly migrated
SQLite DB with synthetic fixtures). Raw evidence:

* `docs/sqe/evidence/area1/defect-probe.txt` — actual behaviour, printed by `php tests/team/unit/tools/defect_probe.php`
* `docs/sqe/evidence/area1/known-defect-tests.txt` — the failing expected-behaviour tests
  (`packages/bin/phpunit -c tests/team/unit/phpunit.xml --no-coverage --group known-defect`)

The tests that expose them live in `tests/team/unit/tests/KnownDefectTest.php`, group `known-defect`, which
`phpunit.xml` excludes by default so a recorded defect does not block CI (they are run separately and are
expected to FAIL until the defect is fixed).

Severity: S1 critical … S4 cosmetic. Priority: P1 fix now … P3 later.

| ID | Title | Sev | Prio | Linked |
|---|---|---|---|---|
| D-A1-01 | Undo of a partly consumed purchase is allowed and leaves stock and journal inconsistent | S2 | P1 | FR-09, BR-04, A-02 |
| D-A1-02 | Consume from a specific stock entry silently consumes less than requested | S2 | P2 | FR-06, FR-08, BR-01 |
| D-A1-03 | Purchase with an explicit due date accepts a non-existent location | S3 | P2 | FR-03, FR-01 |
| D-A1-04 | Tare-weight consume with a gross weight above tare + stock still consumes | S3 | P2 | FR-04, BR-03 |
| D-A1-05 | Consume of a parent product with sub-product substitution ignores the sub-product stock | S3 | P3 | FR-05, BR-01 |

---

## D-A1-01 — Undo of a partly consumed purchase is allowed and leaves stock and journal inconsistent

**Status: fixed** by the pull request "Fix: undo of a partly consumed purchase" (`StockService::UndoBooking`). Regression tests: UT-BR04-25/26/27 (unit), UC-02-EXC3 (E2E). The pipeline failed before the fix and passed after it.

| Field | Value |
|---|---|
| Severity / Priority | **S2** (corrupts the shared record of W1/W2; no crash) / **P1** |
| Category | Functional — business-rule violation (state transition BR-04), data integrity |
| Linked | FR-09, BR-04, assumption A-02 (confirmed) |
| Test | `UT-KD-01` `KnownDefectTest::undoPurchaseAfterPartialConsumeMustBeRefused` |

**Steps**
1. Active product, stock 0. `AddProduct(p, 10, '2030-01-01', 'purchase', …)` → booking #1 purchase +10 (stock_id S).
2. `ConsumeProduct(p, 4, false, 'consume')` → booking #2 consume −4 on the same stock entry S. Stock 6.
3. `UndoBooking(1)`.

**Expected** (A-02, BR-04 "undo of an Active booking that has later dependent bookings on the same stock entry is
disallowed"): exception `Booking has subsequent dependent bookings, undo not possible`; stock stays 6; #1 stays Active.

**Actual** (`defect-probe.txt`): `UndoBooking` returns normally; the remaining 6 are deleted, #1 is set
`undone=1`, #2 stays active. Afterwards **stock = 0 but the active journal sums to −4**
(`stock=0 journal_balance=-4`). The stock journal now shows a consumption of goods that were never in stock.

**Root cause (white-box)** L1505: `… AND (correlation_id IS NOT NULL OR correlation_id != :3) AND …`.
For the purchase `:3` is NULL, and in SQL `x != NULL` is NULL, so the parenthesis reduces to
`correlation_id IS NOT NULL`. Only transfer / stock-edit bookings (which carry a correlation id) count as
dependent; a plain consume (correlation_id NULL) never does. Suggested fix: drop the correlation condition
(exactly what our custom mutator `DependentBookingFilterRemoval` does — see `docs/sqe/area1/mutation.md`).

---

## D-A1-02 — Consume from a specific stock entry silently consumes less than requested

| Field | Value |
|---|---|
| Severity / Priority | **S2** (request reported as successful, wrong quantity booked) / **P2** |
| Category | Functional — boundary check on the wrong set (BR-01 upper limit) |
| Linked | FR-06, FR-08, BR-01 |
| Test | `UT-KD-02` `KnownDefectTest::consumeMoreThanSpecificEntryMustBeRejected` |

**Steps**
1. Purchase 2 (due 2030-01-01) and 8 (due 2031-01-01) of the same product — two stock entries, total 10.
2. `ConsumeProduct(p, 5, false, 'consume', <stock_id of the entry holding 2>)`.

**Expected** FR-06: a consume larger than the available stock (here: the chosen entry, 2) is rejected with
`Amount to be consumed cannot be > current unopened stock amount …` and nothing changes.

**Actual** returns a transaction id (success); only **2** are consumed (one booking −2), stock 10 → 8. The caller
asked for 5 and is told it worked.

**Root cause** L410–421 compare the amount with the stock of the whole product (or location), not with the
filtered `$potentialStockEntries` of the specific entry (L405–408); the FIFO loop then simply runs out of entries.

---

## D-A1-03 — Purchase with an explicit due date accepts a non-existent location

| Field | Value |
|---|---|
| Severity / Priority | **S3** (orphan stock row, invisible in every location view) / **P2** |
| Category | Input validation |
| Linked | FR-03 (invalid input rejected, no stock change), FR-01 |
| Test | `UT-KD-03` `KnownDefectTest::purchaseAtUnknownLocationWithDueDateMustBeRejected` |

**Steps** `AddProduct(p, 1, '2030-01-01', 'purchase', today, null, 999999)` (location 999999 does not exist).

**Expected** `Location does not exist`, no stock change (as happens when no due date is given — UT-FR03-04).

**Actual** success; a stock entry and a purchase booking with `location_id = 999999` are written
(`journal: #1 purchase 1 undone=0 loc=999999`). The same call without a due date is rejected.

**Root cause** the `LocationExists()` check (L148) sits inside `if ($bestBeforeDate == null)`; with a due date it is
skipped. The API (`StockApiController::AddProduct`) passes any numeric `location_id` through, so this is reachable
over HTTP as well (to be confirmed by Area 2/3 at API level).

---

## D-A1-04 — Tare-weight consume with a gross weight above tare + stock still consumes

| Field | Value |
|---|---|
| Severity / Priority | **S3** (wrong stock for tare products; needs an unusual input) / **P2** |
| Category | Functional — business rule BR-03 (missing upper limit) |
| Linked | FR-04, BR-03 |
| Test | `UT-KD-04` `KnownDefectTest::tareConsumeAboveCurrentGrossMustBeRejected` |

**Steps** tare product (tare 200), net stock 1000 (gross 1200). `ConsumeProduct(p, 1300, false, 'consume')`.

**Expected** the entered amount is the new gross weight; a gross weight of 1300 g means the container got
*heavier* than the 1200 g the system knows, which cannot be a consumption → reject (symmetrical to the purchase
rule "gross must be > tare + stock").

**Actual** success; **100 is consumed** (stock 1000 → 900, booking −100), because L398 takes
`abs(1300 − 1000 − 200)`. The real content (1100 g) and the system (900 g) now differ by 200 g.

---

## D-A1-05 — Consume of a parent product with sub-product substitution ignores the sub-product stock

| Field | Value |
|---|---|
| Severity / Priority | **S3** (feature unusable for parents without own stock) / **P3** |
| Category | Functional — inconsistent limit check (BR-01) |
| Linked | FR-05, BR-01 |
| Test | `UT-KD-05` `KnownDefectTest::substitutionMustCountSubProductStock` |

**Steps** parent product with `no_own_stock = 1`, sub product with stock 5. `GetProductDetails(parent)` reports
`stock_amount_aggregated = 5`. `ConsumeProduct(parent, 2, …, allowSubproductSubstitution = true)`.

**Expected** 2 are consumed from the sub product (the FIFO loop L428–511 is explicitly allowed to use sub-product
entries).

**Actual** `Amount to be consumed cannot be > current unopened stock amount …`; nothing consumed.

**Root cause** the limit check (L412/416) sums only `product_id = parent`, while the entries to consume come from
`GetProductStockEntries(…, $allowSubproductSubstitution)` which include the sub products.

---

### Observations (not raised as defects)

* **O-A1-01** `UndoBooking` of a `self-production` booking (accepted by `AddProduct`) is refused with
  "This booking cannot be undone" (UT-BR04-08). FR-09 only names purchase/consume, so recorded as a limitation.
* **O-A1-02** A tare consume with an unchanged gross weight posts 0 and returns a transaction id without writing a
  booking (UT-BR03-20). Harmless, but the UI shows a success message for a no-op.
* **O-A1-03** (code reading only, not executed — label printing is out of scope) `helpers/WebhookRunner.php`
  catches `RequestException` without importing it (`Grocy\Helpers\RequestException` does not exist), so a failing
  label-printer webhook would propagate out of `AddProduct` after the stock row is already saved.
