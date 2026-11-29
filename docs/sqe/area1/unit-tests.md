# Area 1 — White-box unit tests of the W1/W2 business logic

Owner: Member 1 (23I-0053). Suite: `tests/team/unit/` (PHPUnit 13.4.8, PHP 8.5.13, Xdebug 3.5.3, SQLite 3.53.4).
Related: `coverage.md` (numbers), `mcdc.md` (MCC / MC/DC), `cyclomatic.md`, `mutation.md`, `ci-thresholds.md`,
defects in `../defects/found-area1.md`. Raw outputs: `../evidence/area1/`.

## 1. Scope decision

"All server-side business logic of the two workflows" = the code that W1 and W2 execute **after** the HTTP
layer has parsed the request. Following the call chain from `StockApiController::AddProduct / ConsumeProduct /
UndoBooking / UndoTransaction`:

| Method (StockService) | Lines | Role | In the 100 % target? |
|---|---|---|---|
| `AddProduct` | 112–305 | W1: BR-01 (amount > 0), BR-02 (default due date), BR-03 (tare purchase), FR-01/02/03/04 | **yes** — except label printing L227–240, L280–293 (justified in `coverage.md` §3) |
| `ConsumeProduct` | 365–524 | W2: BR-01 (0 < amount ≤ stock), BR-03 (tare consume), FIFO, FR-05…FR-08 | **yes** |
| `UndoBooking` | 1485–1668 | W1+W2: BR-04 state change, FR-09 | **yes** (all booking types, because every type can be a dependent booking) |
| `UndoTransaction` | 1670–1683 | W1+W2: FR-09 "whole transaction" | **yes** |
| `ProductExists`, `LocationExists` | 1855–1865 | guards used by the above | **yes** |
| `GetProductDetails`, `GetProductStockEntries`, `GetCurrentStock`, `CompactStockEntries`, `AddMissingProductsToShoppingList` | — | helpers *called* by the above; measured and reported, not targeted | reported only |
| Controllers, views, other StockService actions (inventory, transfer, open, edit as actions) | — | HTTP / UI / out-of-scope actions (test basis §7) | no — other areas |

Transfer / open / stock-edit are used only as **fixtures** (through the real service methods) to create the
dependent bookings that BR-04 must handle.

## 2. Harness (how a test runs)

* `bootstrap.php` loads Composer only. `Support\GrocyTestEnvironment::boot()` (first `setUp` of a process) defines
  `GROCY_DATAPATH` (private temp dir per process), `GROCY_USER_ID = 1`, includes `config-dist.php` (all
  `Setting()` defaults) and sets the production `error_reporting` of `app.php`.
* **Golden DB**: `DatabaseMigrationService::MigrateDatabase()` once (all migrations, ≈ 2 s), cached in
  `<sys temp>/grocy-sqe-unit/golden-<sha256 of migrations + SQLite version>.db`, shared by all PHPUnit / Infection
  processes; published with an atomic rename.
* **Per test** `freshDatabase()`: reset the static singletons by reflection (`DatabaseService::$DbConnection`,
  `$DbConnectionRaw`, `$instance`, `BaseService::$Instances`, `UsersService::$UserSettingsCache`,
  `LocalizationService::$InstanceMap`) and copy the golden DB → independent, order-free tests.
* **Fixtures** (`Support\Fixtures`): synthetic products (plain, tare 200 g, inactive, min-stock, parent / sub product,
  other unit with/without QU conversion, `default_best_before_days` −2/−1/0/1/7, freezing days −2/−1/0/30), locations
  (Fridge id 2 from the migrations, "UT Pantry", "UT Freezer" `is_freezer = 1`, inactive "UT Closed Store").
* **Feature flag** row of BR-02: `FreezingFeatureFlagOffTest` runs in a separate process and defines
  `GROCY_FEATURE_FLAG_STOCK_PRODUCT_FREEZING = false` before booting.
* Assertions check both halves of the shared record (stock rows + journal) and, for rejections, the exact message
  **and** unchanged stock/journal (`assertRejectedWithoutChange`).

Run: `packages/bin/phpunit -c tests/team/unit/phpunit.xml --no-coverage --testdox` (all commands in `ci-thresholds.md`).
The test names printed by `--testdox` start with the test ID (`../evidence/area1/testdox.txt`).

## 3. Test catalogue (ID → requirement → technique)

Technique codes: **EP** equivalence partitioning (V valid / I invalid class), **BVA** 3-point boundary value
analysis, **DT** decision table rule, **ST** state transition, **WB** white-box path/branch test, **KD** known defect
(expected behaviour, fails on 4.7.1, excluded by default).

### W1 Purchase — `PurchaseTest`, `DueDateRuleTest`, `FreezingFeatureFlagOffTest`, `TareWeightRuleTest`

| ID | What is checked | FR / BR | Technique |
|---|---|---|---|
| UT-FR01-01 | purchase 10 → 1 stock entry + 1 purchase booking, same stock_id, stock 0 → 10 (worked example) | FR-01, FR-11 | EP-V |
| UT-FR01-02 | caller-supplied transaction id is kept | FR-01 | WB |
| UT-FR01-03/04/05 | transaction types purchase / inventory-correction / self-production accepted | FR-01 | EP-V (3 classes) |
| UT-FR01-06 | label type 2 → one entry per unit, stock_id `x…` | FR-01 | WB |
| UT-FR01-07 | label type 1 with printer off → one entry | FR-01 | WB |
| UT-FR01-08 | note, shopping location, purchased date stored | FR-01 | EP-V |
| UT-FR01-09 | two identical purchases compacted into one entry (journal re-pointed) | FR-01 | WB |
| UT-FR03-01 | unknown product rejected | FR-03 | EP-I |
| UT-FR03-02 | inactive product rejected, no change | FR-03 | EP-I |
| UT-FR03-03 | transaction type "consume" rejected | FR-03 | EP-I |
| UT-FR03-04 | unknown location (no due date) rejected | FR-03 | EP-I |
| UT-FR03-05 | inactive location (no due date) rejected | FR-03 | EP-I |
| UT-BR01-01 | amount 0.0001 accepted | BR-01, FR-01 | BVA (just above 0) |
| UT-BR01-02 | amount 0 rejected, no change | BR-01, FR-03 | BVA (at 0) |
| UT-BR01-03 | amount −0.0001 rejected | BR-01, FR-03 | BVA (just below 0) |
| UT-BR01-04 | amount −5 rejected | BR-01, FR-03 | EP-I (amount < 0) |
| UT-BR02-01 … 13 | default due date decision table rows R1–R10 + BVA (see §5) | BR-02, FR-02 | DT, BVA |
| UT-BR02-07 | feature flag off (separate process) | BR-02, FR-02 | DT row R7 / MC/DC |
| UT-BR03-01 … 09, 21, 22 | tare purchase decision table + BVA (see §6) | BR-03, FR-04 | DT, BVA, EP |

### W2 Consume — `ConsumeTest`, `TareWeightRuleTest`, `SubProductSubstitutionTest`

| ID | What is checked | FR / BR | Technique |
|---|---|---|---|
| UT-FR05-01 | worked example: 10 − 4 = 6, consume booking −4, used_date, same stock_id, journal = stock | FR-05, FR-11 | EP-V |
| UT-FR05-02 | first-due-first-out over two entries (whole + split) in one transaction | FR-05 | WB |
| UT-FR05-03 | small consume splits only the first entry (loop `break` at amount 0) | FR-05 | WB |
| UT-FR05-04 | type inventory-correction accepted | FR-05 | EP-V |
| UT-FR05-05 | type purchase rejected | FR-05 | EP-I |
| UT-FR05-06 | unknown product rejected | FR-05 | EP-I |
| UT-FR05-07 | inactive product rejected, no change | FR-05 | EP-I |
| UT-FR05-08 | caller transaction id used | FR-05 | WB |
| UT-FR05-09 | auto-add below min stock → shopping list entry of the missing amount | FR-05 | WB |
| UT-FR05-10 | no auto-add by default | FR-05 | WB |
| UT-FR05-11 | opened entry consumed first | FR-05 | WB |
| UT-FR05-12 | sub product in another unit with conversion (1 Piece = 2 Pack) used first | FR-05 | WB |
| UT-FR05-13 | sub product without conversion consumed 1:1 | FR-05 | WB |
| UT-FR05-14 | substitution allowed, parent entry first (split) | FR-05 | WB |
| UT-FR05-15 | substitution allowed, parent entry taken whole (L473 a ∧ ¬d) | FR-05 | WB / MC/DC |
| UT-FR06-01 | worked example: stock 6, consume 7 rejected, stock 6 | FR-06, BR-01 | EP-I |
| UT-FR06-02 | consume with no stock rejected | FR-06, BR-01 | EP-I |
| UT-BR01-05/06/07 | consume 0.0001 ok / 0 rejected / −0.0001 rejected | BR-01 | BVA (lower limit 0) |
| UT-BR01-08/09/10 | consume 9.9999 ok / 10 ok (entry deleted) / 10.0001 rejected (stock 10) | BR-01, FR-06 | BVA (upper limit = stock) |
| UT-BR01-11/12/13 | at a location holding 4 (total 10): 3.9999 ok / 4 ok / 4.0001 rejected | BR-01, FR-06, FR-08 | BVA (limit = stock at location) |
| UT-FR07-01 | spoiled flag stored | FR-07 | EP-V |
| UT-FR08-01 | unknown location rejected | FR-08 | EP-I |
| UT-FR08-02 | specific stock entry consumed instead of FIFO entry | FR-08 | EP-V |
| UT-BR03-10 … 20, 23 | tare consume decision table + BVA (see §6) | BR-03, FR-04 | DT, BVA |

### Undo (W1 + W2) — `UndoStateTest`, `UndoOtherBookingTypesTest`

| ID | What is checked | FR / BR | Technique |
|---|---|---|---|
| UT-BR04-01 | ACTIVE → UNDONE: undo purchase removes entry | BR-04, FR-09 | ST (allowed) |
| UT-BR04-02 | ACTIVE → UNDONE: undo consume restores entry (stock_id, date, location, price) | BR-04, FR-09 | ST (allowed) |
| UT-BR04-03 | UNDONE → undo purchase again rejected | BR-04 | ST (disallowed from UNDONE) |
| UT-BR04-04 | UNDONE → undo consume again rejected (no double stock) | BR-04 | ST (disallowed from UNDONE) |
| UT-BR04-05 | non-existent booking rejected | BR-04 | ST (invalid event) / EP-I |
| UT-BR04-06 | ACTIVE → BLOCKED (later transfer) → undo rejected | BR-04 | ST (disallowed from BLOCKED) |
| UT-BR04-07 | BLOCKED → (undo dependent) → ACTIVE → UNDONE | BR-04 | ST (allowed) |
| UT-BR04-08 | ACTIVE self-production → undo rejected, stays ACTIVE | BR-04 | ST (disallowed for type) |
| UT-BR04-09 / 10 | undo inventory-correction + / − | BR-04, FR-09 | ST, MC/DC |
| UT-BR04-11 | undo consume of an opened entry restores open flag | FR-09 | WB |
| UT-BR04-12 | inventory-correction amount 0 (synthetic row) cannot be undone | BR-04 | MC/DC (M6 row 3) |
| UT-BR04-13 | UndoTransaction restores a FIFO consume over two entries | FR-09 | WB |
| UT-BR04-14 | UndoTransaction twice rejected | BR-04 | ST (disallowed from UNDONE) |
| UT-BR04-15 | unknown transaction rejected | BR-04 | EP-I |
| UT-BR04-16 | UndoTransaction of a transfer (skip-correlated path) | FR-09 | WB / MC/DC M4 |
| UT-BR04-17 … 23 | undo transfer (whole / partial / target consumed), open, stock edit (unopened / opened / entry deleted) | BR-04, FR-09 | WB (all UndoBooking branches) |
| UT-BR04-24 | UndoTransaction whose booking has a later dependent booking → rejected | BR-04 | ST / basis path P21 |
| UT-BR04-25 | Undo of a purchase whose entry was partly consumed → rejected, stock = journal (regression test of the D-A1-01 fix; replaces UT-KD-01) | BR-04, FR-09 | ST T11 |
| UT-BR04-26 | Undo of a positive inventory correction whose entry was partly consumed → rejected | BR-04 | MC/DC of the fix condition (C2 = inventory-correction, C3 = amount > 0 true) |
| UT-BR04-27 | Undo of a negative inventory correction with a later consume → allowed (does not create the entry) | BR-04 | MC/DC of the fix condition (C3 false) |

### Mutation-driven additions — `MutationKillerTest`

Tests added after the first Infection run to kill surviving mutants (mapped mutant by mutant in `mutation.md` §4).
Together with UT-BR03-22/23, UT-FR05-15 and UT-BR04-24 they carry `#[Group('added-after-baseline')]`, so the
baseline suite (103 tests) can be re-run for the before/after comparison.

| ID | What is checked | FR / BR | Kills |
|---|---|---|---|
| UT-MK-01 | unknown product + amount 0 → product error first (purchase) | FR-03 | L116 Throw_ |
| UT-MK-02 | unknown product + amount 0 → product error first (consume) | FR-05 | L369 Throw_ |
| UT-MK-03 | label-per-unit bookings are 1 each; journal = stock | FR-01 | L198 ±1 |
| UT-MK-04 | tare consume with default arguments = gross | BR-03, FR-04 | L365 FalseValue |
| UT-MK-05 | no sub-product substitution by default | FR-05 | L365 FalseValue |
| UT-MK-06 | sub-product conversion not reused for parent entries | FR-05 | L473 LogicalAnd |
| UT-MK-07 | undo of a whole transfer leaves no zero-amount row | FR-09, BR-04 | L1556 DecrementInteger |
| UT-MK-08 | undo of "opened" re-closes only one of two identical rows | FR-09 | L1609 IncrementInteger |
| UT-MK-09 | undone "opened" booking is UNDONE (+ timestamp) | BR-04 | L1617/1618 |
| UT-MK-10 | both stock-edit bookings are UNDONE | BR-04 | L1659/1660 |
| UT-MK-11 | undo of a transfer restores the source location | FR-09 | L1577 LocationFilterRemoval (custom) |

### Known defects — `KnownDefectTest` (group `known-defect`, excluded by default)

| ID | Defect | FR / BR |
|---|---|---|
| ~~UT-KD-01~~ | D-A1-01 — **fixed** (pull request "Fix: undo of a partly consumed purchase"); now the default-suite test UT-BR04-25 | BR-04, FR-09 |
| UT-KD-02 | D-A1-02 consume > specific entry must be rejected | FR-06, FR-08, BR-01 |
| UT-KD-03 | D-A1-03 unknown location with due date must be rejected | FR-03 |
| UT-KD-04 | D-A1-04 tare consume above tare + stock must be rejected | BR-03, FR-04 |
| UT-KD-05 | D-A1-05 substitution must count sub-product stock | FR-05, BR-01 |

Why excluded by default: they assert the *required* behaviour and therefore fail on Grocy 4.7.1. Keeping them in
the default run would make every pipeline red for a defect that is already recorded; deleting them would lose the
regression check for the fix. `phpunit.xml` → `<groups><exclude><group>known-defect</group></exclude></groups>`;
run them with `--group known-defect` (output: `../evidence/area1/known-defect-tests.txt`).

## 4. Equivalence partitions and boundaries (BR-01)

| Input | Valid classes | Invalid classes | Boundary (3-point) |
|---|---|---|---|
| purchase amount | > 0 (UT-FR01-01) | = 0 (UT-BR01-02), < 0 (UT-BR01-04) | −0.0001 / 0 / 0.0001 → UT-BR01-03 / -02 / -01 |
| consume amount, lower | > 0 | ≤ 0 | −0.0001 / 0 / 0.0001 → UT-BR01-07 / -06 / -05 |
| consume amount vs product stock S = 10 | ≤ S | > S (UT-FR06-01), no stock (UT-FR06-02) | 9.9999 / 10 / 10.0001 → UT-BR01-08 / -09 / -10 |
| consume amount vs stock at location L = 4 | ≤ L | > L although ≤ total | 3.9999 / 4 / 4.0001 → UT-BR01-11 / -12 / -13 |
| product | active, existing | unknown (UT-FR03-01, UT-FR05-06), inactive (UT-FR03-02, UT-FR05-07) | — |
| location | none, active existing | unknown (UT-FR03-04, UT-FR08-01), inactive (UT-FR03-05) | — |
| transaction type (purchase) | purchase, inventory-correction, self-production | any other (UT-FR03-03) | — |
| transaction type (consume) | consume, inventory-correction | any other (UT-FR05-05) | — |

Step ε = 0.0001 = the smallest amount the UI accepts (`stock_decimal_places_amounts = 4`). One invalid value per test.

## 5. Decision table BR-02 (default due date, no due date given unless R1)

| Rule | C0 due date given | C1 feature flag | C2 location given | C3 freezer | C4 freezing days ≥ −1 | C5 freezing = −1 | C6 best-before = −1 | C7 best-before > 0 | Action: due date | Test |
|---|---|---|---|---|---|---|---|---|---|---|
| R1 | Y | – | – | – | – | – | – | – | as given | UT-BR02-01 |
| R2 | N | Y | Y | Y | Y | Y | – | – | 2999-12-31 | UT-BR02-02 |
| R3 | N | Y | Y | Y | Y | N | – | – | today + freezing days | UT-BR02-03, -11 (0 days) |
| R4 | N | Y | Y | Y | N | – | N | Y | today + best-before | UT-BR02-04 |
| R4' | N | Y | Y | Y | N | – | Y | – | 2999-12-31 | UT-BR02-13 |
| R5 | N | Y | Y | N | – | – | N | Y | today + best-before | UT-BR02-05 |
| R6 | N | Y | N | – | – | – | N | Y | today + best-before | UT-BR02-06 |
| R7 | N | N | Y | Y | Y | N | N | Y | today + best-before | UT-BR02-07 (separate process) |
| R8 | N | Y | Y | N | – | – | Y | – | 2999-12-31 | UT-BR02-08 |
| R9 | N | Y | Y | N | – | – | N | Y | today + 1 | UT-BR02-09 |
| R10 | N | Y | Y | N | – | – | N | N | today | UT-BR02-10 (0), UT-BR02-12 (−2) |

BVA: freezing days −2 / −1 / 0 → UT-BR02-04 / -02 / -11; best-before days −2 / −1 / 0 / 1 → UT-BR02-12 / -08 / -10 / -09.

## 6. Decision tables BR-03 (tare weight; tare 200, net stock 1000 ⇒ gross 1200)

Purchase (`AddProduct`):

| Rule | tare handling | addExactAmount | adjusted amount ≤ tare + stock | Action | Tests |
|---|---|---|---|---|---|
| P1 | N | N | – | post amount | UT-BR03-01 |
| P2 | N | Y | – | post amount (flag ignored) | UT-BR03-02 |
| P3 | Y | N | N | post gross − stock − tare | UT-BR03-03 (empty stock), -04, -09 (1200.0001) |
| P4 | Y | N | Y | reject | UT-BR03-05, -07 (1199.9999), -08 (1200), -22 (50) |
| P5 | Y | Y | N | post the entered amount | UT-BR03-06 |
| P6 | Y | Y | Y | — infeasible (amount > 0 already enforced) | — |
| — | Y | N | — | amount 0 rejected by BR-01 before tare | UT-BR03-21 |

Consume (`ConsumeProduct`):

| Rule | tare handling | consumeExactAmount | adjusted amount < tare | Action | Tests |
|---|---|---|---|---|---|
| C1 | N | N | – | consume amount | UT-BR03-10 |
| C2 | N | Y | – | consume amount (flag ignored) | UT-BR03-11 |
| C3 | Y | N | N | consume abs(gross − stock − tare) | UT-BR03-12, -15 (200), -16 (200.0001), -20 (1200 ⇒ 0) |
| C4 | Y | N | Y | reject | UT-BR03-13, -14 (199.9999), -23 (100) |
| C5 | Y | Y | N | consume the entered net amount | UT-BR03-17, -19 (1000 = stock) |
| C6 | Y | Y | Y | reject (net > stock) | UT-BR03-18 (1000.0001) |
| (C3 defect) | Y | N | N, gross > tare + stock | should reject — consumes | UT-KD-04 (D-A1-04) |

## 7. State transitions BR-04

```mermaid
stateDiagram-v2
    [*] --> ACTIVE: purchase / consume / inventory-correction booking written
    ACTIVE --> UNDONE: undo [no later correlated booking] (UT-BR04-01, -02, -09, -10)
    ACTIVE --> BLOCKED: transfer or stock edit of the same stock entry (UT-BR04-06)
    BLOCKED --> ACTIVE: undo of the dependent booking (UT-BR04-07)
    BLOCKED --> BLOCKED: undo -> "subsequent dependent bookings" (UT-BR04-06, -24)
    UNDONE --> UNDONE: undo -> "does not exist or was already undone" (UT-BR04-03, -04, -14)
    ACTIVE --> ACTIVE: undo of a type that cannot be undone (UT-BR04-08)
```

| # | From | Event | Guard | To | Allowed? | Test |
|---|---|---|---|---|---|---|
| T1 | ACTIVE (purchase) | undo | no later correlated booking | UNDONE, entry deleted | yes | UT-BR04-01 |
| T2 | ACTIVE (consume) | undo | — | UNDONE, amount restored | yes | UT-BR04-02 |
| T3 | UNDONE | undo | — | UNDONE (error) | **no** | UT-BR04-03, UT-BR04-04 |
| T4 | ACTIVE | transfer of the entry | — | BLOCKED | yes | UT-BR04-06 |
| T5 | BLOCKED | undo | later correlated booking exists | BLOCKED (error) | **no** | UT-BR04-06, UT-BR04-24 |
| T6 | BLOCKED | undo of the dependent transfer | — | ACTIVE | yes | UT-BR04-07 |
| T7 | ACTIVE (after T6) | undo | — | UNDONE | yes | UT-BR04-07 |
| T8 | ACTIVE (self-production) | undo | type not undoable | ACTIVE (error) | **no** | UT-BR04-08 |
| T9 | — (no booking) | undo | — | error | **no** | UT-BR04-05, UT-BR04-15 |
| T10 | UNDONE (transaction) | undo transaction | — | error | **no** | UT-BR04-14 |
| T11 | ACTIVE (purchase) | partial consume of the entry | — | BLOCKED (A-02) | yes, after the D-A1-01 fix | UT-BR04-25, UT-BR04-26 |

Every allowed transition and at least one disallowed event from each state (ACTIVE: T8; BLOCKED: T5; UNDONE: T3)
is tested.

## Fix of D-A1-01 (added with the fix pull request)

The new decision in `UndoBooking` (`C1 purchase` OR (`C2 inventory-correction` AND `C3 amount > 0`)) has these MC/DC independence pairs:

| Condition | Pair (test → test) | Outcome change |
|---|---|---|
| C1 | UT-BR04-25 (purchase, C1 = T) ↔ UT-BR04-10 (negative inventory correction, all F) | stock-creating → general rule |
| C2 | UT-BR04-26 (C2 = T, C3 = T) ↔ UT-BR04-25 with C1 only (a consume booking, C2 = F, see UT-BR04-01) | |
| C3 | UT-BR04-26 (C3 = T) ↔ UT-BR04-27 (C3 = F) | rejected ↔ allowed |

After the fix, all 119 + 2 default tests pass. Coverage stays at 100 % line and branch for every in-scope method. UndoBooking's CCN rises from 22 to 25.
