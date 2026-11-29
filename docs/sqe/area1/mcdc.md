# Area 1 — Critical module: MCC tables and MC/DC pairs

Owner: Member 1 (23I-0053). Critical module = the W1/W2 business-rule code of `services/StockService.php`
(`AddProduct`, `ConsumeProduct`, `UndoBooking`). Every compound decision in that code is analysed below:

1. a full **MCC table** (multiple condition coverage: all 2ⁿ combinations of the simple conditions),
2. the **feasibility** of each row (feasible / masked by short-circuit / infeasible) and the test that executes it,
3. the **MC/DC independence pairs** derived from the MCC table (for each condition two rows that differ in that
   condition, give different decision outcomes, and — where possible — agree in all other conditions).

PHP evaluates `&&`/`||` with short-circuit, so a condition to the right of a deciding operand is *not evaluated*
("–" in the tables). Rows that differ only in non-evaluated conditions are the same execution ("masked"); we
then use **masking MC/DC** (DO-178C allows a non-evaluated condition to differ inside a pair). Pairs that are
also *unique-cause* (all other conditions equal) are marked **UC**.

Test IDs refer to `docs/sqe/area1/unit-tests.md` (all tests are in `tests/team/unit/tests/`).

---

## M1 — BR-02 freezer decision, `AddProduct` L157

```php
if (GROCY_FEATURE_FLAG_STOCK_PRODUCT_FREEZING && $locationId !== null && $location->is_freezer == 1
    && $productDetails->product->default_best_before_days_after_freezing >= -1)
```

A = feature flag on · B = location given · C = location is a freezer · D = freezing days ≥ −1.
Outcome T = due date from freezing days, F = fall through to `default_best_before_days`.

### MCC table (16 rows)

| # | A | B | C | D | Evaluated as | Outcome | Feasibility | Test |
|---|---|---|---|---|---|---|---|---|
| 1 | F | F | F | F | F – – – | F | masked by row 8 | — |
| 2 | F | F | F | T | F – – – | F | masked by row 8 | — |
| 3 | F | F | T | F | F – – – | F | infeasible (no location ⇒ no freezer) | — |
| 4 | F | F | T | T | F – – – | F | infeasible (no location ⇒ no freezer) | — |
| 5 | F | T | F | F | F – – – | F | masked by row 8 | — |
| 6 | F | T | F | T | F – – – | F | masked by row 8 | — |
| 7 | F | T | T | F | F – – – | F | masked by row 8 | — |
| 8 | F | T | T | T | F – – – | F | **feasible — separate PHP process** | **UT-BR02-07** |
| 9 | T | F | F | F | T F – – | F | masked by row 10 | — |
| 10 | T | F | F | T | T F – – | F | **feasible** | **UT-BR02-06** |
| 11 | T | F | T | F | T F – – | F | infeasible (no location ⇒ no freezer) | — |
| 12 | T | F | T | T | T F – – | F | infeasible (no location ⇒ no freezer) | — |
| 13 | T | T | F | F | T T F – | F | masked by row 14 | — |
| 14 | T | T | F | T | T T F – | F | **feasible** | **UT-BR02-05** |
| 15 | T | T | T | F | T T T F | F | **feasible** | **UT-BR02-04** (−2), UT-BR02-13 |
| 16 | T | T | T | T | T T T T | **T** | **feasible** | **UT-BR02-03** (30), UT-BR02-02 (−1), UT-BR02-11 (0) |

Distinct feasible executions: 5 (rows 8, 10, 14, 15, 16) = n + 1 for n = 4 — all executed.

**Constant feature flag (A).** `GROCY_FEATURE_FLAG_STOCK_PRODUCT_FREEZING` is a PHP *constant* defined once per
process by `config-dist.php` (`Setting()`), so A = F cannot be produced in the normal test process.
`FreezingFeatureFlagOffTest` runs with `#[RunTestsInSeparateProcesses]`; its `settingOverrides()` makes
`GrocyTestEnvironment::boot()` define the constant as `false` **before** `config-dist.php` is loaded. PHPUnit
merges the child-process coverage, which is why line 157's A = F branch shows as covered in the report.

### MC/DC pairs (from the MCC table)

| Condition | Pair (rows) | Outcomes | Other conditions | Tests |
|---|---|---|---|---|
| A | 8 ↔ 16 | F ↔ T | B, C, D equal (T) — **UC** | UT-BR02-07 ↔ UT-BR02-03 |
| B | 10 ↔ 16 | F ↔ T | C not evaluated in row 10 (masking) | UT-BR02-06 ↔ UT-BR02-03 |
| C | 14 ↔ 16 | F ↔ T | A, B, D equal — **UC** | UT-BR02-05 ↔ UT-BR02-03 |
| D | 15 ↔ 16 | F ↔ T | A, B, C equal — **UC** | UT-BR02-04 ↔ UT-BR02-03 |

Minimal MC/DC set: {UT-BR02-03, -04, -05, -06, -07} (5 tests). B can never be shown with a unique-cause pair:
with B = F there is no location, so C has no value — the infeasible rows 3/4/11/12.

Nested single-condition decisions of BR-02: L159 `freezing == −1` (T: UT-BR02-02, F: UT-BR02-03);
L168 `best_before == −1` (T: UT-BR02-08, F: UT-BR02-09); L172 `best_before > 0` (T: UT-BR02-09, F: UT-BR02-10);
L146 `due date == null` (T: all others, F: UT-BR02-01).

---

## M2 — BR-03 tare purchase, `AddProduct` L130–143

```php
if ($product->enable_tare_weight_handling == 1) {                 // T
    if ($addExactAmount) { $amount = stock + tare + $amount; }    // X
    if ($amount <= tare + stock) { throw …; }                     // G (evaluated on the adjusted amount)
    $amount = $amount - stock - tare;
}
```

Derived decision "purchase rejected by BR-03" = T ∧ G, where G depends on X.
Fixture: tare 200, net stock 1000 (gross 1200).

### MCC table (T, X, G — 8 rows)

| # | T | X | G | Outcome | Feasibility | Test |
|---|---|---|---|---|---|---|
| 1 | F | F | – | posted as entered | feasible | UT-BR03-01 |
| 2 | F | F | – (T) | posted as entered | masked by row 1 (G not evaluated) | — |
| 3 | F | T | – | posted as entered (X ignored) | feasible | UT-BR03-02 |
| 4 | F | T | – (T) | posted as entered | masked by row 3 | — |
| 5 | T | F | F | posted gross − stock − tare | feasible | UT-BR03-04, UT-BR03-09 (BVA 1200.0001) |
| 6 | T | F | T | **rejected** | feasible | UT-BR03-05, UT-BR03-07 (1199.9999), UT-BR03-08 (1200) |
| 7 | T | T | F | posted exactly the entered amount | feasible | UT-BR03-06, UT-BR03-22 |
| 8 | T | T | T | rejected | **infeasible**: adjusted amount = stock + tare + a with a > 0 (BR-01 guard L120) ⇒ always > tare + stock | — |

### MC/DC pairs

| Condition | Pair | Outcomes | Tests |
|---|---|---|---|
| G | 5 ↔ 6 | posted ↔ rejected, T and X equal — **UC** | UT-BR03-04 ↔ UT-BR03-05 |
| X | 7 ↔ 6 | posted ↔ rejected, **same input 50**, T equal — **UC** | UT-BR03-06 (exact 50) ↔ UT-BR03-22 (gross 50) |
| T | 6 ↔ 1 | rejected ↔ posted; G not evaluated in row 1 (masking) | UT-BR03-05 ↔ UT-BR03-01 |

Row 8 being infeasible means the `throw` after an exact-amount adjustment is dead for valid inputs — the mutation
analysis confirms it (see `mutation.md`, mutants on L137 with X = true are equivalent).

---

## M3 — BR-03 tare consume, `ConsumeProduct` L387–399

```php
if ($product->enable_tare_weight_handling == 1) {                  // T
    if ($consumeExactAmount) { $amount = stock + tare - $amount; } // Y
    if ($amount < tare) { throw …; }                               // L
    $amount = abs($amount - stock - tare);
}
```

### MCC table (T, Y, L)

| # | T | Y | L | Outcome | Feasibility | Test |
|---|---|---|---|---|---|---|
| 1 | F | F | – | consumed as entered | feasible | UT-BR03-10 |
| 2 | F | F | – (T) | — | masked by row 1 | — |
| 3 | F | T | – | consumed as entered (Y ignored) | feasible | UT-BR03-11 |
| 4 | F | T | – (T) | — | masked by row 3 | — |
| 5 | T | F | F | consumed abs(gross − stock − tare) | feasible | UT-BR03-12, -15 (200), -16 (200.0001), -20 (1200) |
| 6 | T | F | T | **rejected** | feasible | UT-BR03-13, -14 (199.9999), UT-BR03-23 |
| 7 | T | T | F | consumed the entered net amount | feasible | UT-BR03-17, -19 (1000 = stock) |
| 8 | T | T | T | **rejected** (net amount > stock) | feasible | UT-BR03-18 (1000.0001) |

### MC/DC pairs

| Condition | Pair | Tests |
|---|---|---|
| L | 5 ↔ 6 — **UC** | UT-BR03-12 ↔ UT-BR03-13 |
| Y | 7 ↔ 6, **same input 100** — **UC** | UT-BR03-17 (exact 100 → consumes 100) ↔ UT-BR03-23 (gross 100 → rejected) |
| T | 6 ↔ 1 (masking: L not evaluated in row 1) | UT-BR03-13 ↔ UT-BR03-10 |

Defect D-A1-04 sits in row 5: a gross amount *above* tare + stock is also row 5 and is consumed through `abs()`.

---

## M4 — BR-04 correlated-undo decision, `UndoBooking` L1494

`if (!$skipCorrelatedBookings && !empty($logRow->correlation_id))` — S = not skipping, K = has correlation id.

| # | S | K | Evaluated | Outcome | Feasibility | Test |
|---|---|---|---|---|---|---|
| 1 | F | F | F – | normal undo | feasible (UndoTransaction of a purchase) | UT-BR04-14 |
| 2 | F | T | F – | normal undo | feasible (UndoTransaction of a transfer) | UT-BR04-16 |
| 3 | T | F | T F | normal undo | feasible | UT-BR04-01 … -04 |
| 4 | T | T | T T | **undo all correlated, return** | feasible | UT-BR04-07, -17, -18, -19, -21, -22 |

MC/DC: **S** 2 ↔ 4 (UC: K = T in both) UT-BR04-16 ↔ UT-BR04-17; **K** 3 ↔ 4 (UC) UT-BR04-01 ↔ UT-BR04-17.

---

## M5 — BR-04 purchase-type undo, `UndoBooking` L1511

`$type === 'purchase' || ($type === 'inventory-correction' && $amount > 0)` — P, I, Pos.

| # | P | I | Pos | Evaluated | Outcome | Feasibility | Test |
|---|---|---|---|---|---|---|---|
| 1 | F | F | F | F F – | F | feasible (consume, amount < 0) | UT-BR04-02 |
| 2 | F | F | T | F F – | F | masked by row 1 (e.g. transfer_to, amount > 0) | UT-BR04-17 |
| 3 | F | T | F | F T F | F | feasible (inventory −) | UT-BR04-10, UT-BR04-12 (amount 0) |
| 4 | F | T | T | F T T | **T** | feasible (inventory +) | UT-BR04-09 |
| 5 | T | F | F | T – – | T | infeasible: a purchase booking always has amount > 0 | — |
| 6 | T | F | T | T – – | **T** | feasible | UT-BR04-01 |
| 7 | T | T | F | — | — | infeasible: type cannot be purchase AND inventory-correction | — |
| 8 | T | T | T | — | — | infeasible (same) | — |

MC/DC: **P** 6 ↔ 1 (masking) UT-BR04-01 ↔ UT-BR04-02; **I** 4 ↔ 2 (UC on Pos = T) UT-BR04-09 ↔ UT-BR04-17
(transfer_to has amount > 0 and type ≠ inventory-correction); **Pos** 4 ↔ 3 (UC) UT-BR04-09 ↔ UT-BR04-10.

## M6 — BR-04 consume-type undo, `UndoBooking` L1523 (only reached when M5 is false)

`$type === 'consume' || ($type === 'inventory-correction' && $amount < 0)` — Cn, I, Neg.

| # | Cn | I | Neg | Outcome | Feasibility | Test |
|---|---|---|---|---|---|---|
| 1 | F | F | F | F | feasible (transfer_to, self-production …) | UT-BR04-17, UT-BR04-08 |
| 2 | F | F | T | F | feasible (transfer_from, amount < 0) — masked by row 1 | UT-BR04-18 |
| 3 | F | T | F | F | feasible **only with a hand-made row** (inventory-correction with amount 0; positive ones never get here) | UT-BR04-12 |
| 4 | F | T | T | **T** | feasible | UT-BR04-10 |
| 5 | T | F | F | — | infeasible: a consume booking always has amount < 0 | — |
| 6 | T | F | T | **T** | feasible | UT-BR04-02 |
| 7, 8 | T | T | – | — | infeasible (two types at once) | — |

MC/DC: **Cn** 6 ↔ 2 (UC on Neg = T) UT-BR04-02 ↔ UT-BR04-18; **I** 4 ↔ 2 (UC) UT-BR04-10 ↔ UT-BR04-18;
**Neg** 4 ↔ 3 (UC) UT-BR04-10 ↔ UT-BR04-12. Row 3 needs synthetic data because both services reject amount 0 —
documented in the test.

---

## M7 — BR-04 "subsequent dependent bookings" predicate, `UndoBooking` L1505 (SQL)

```sql
stock_id = :1 AND id != :2 AND (correlation_id IS NOT NULL OR correlation_id != :3) AND id > :2 AND undone = 0
```

Evaluated per later row `b` of the journal. The interesting part is the parenthesis with SQL three-valued logic
(`:3` = correlation id of the booking being undone):

| # | b.correlation_id | :3 | c1 = `IS NOT NULL` | c2 = `!= :3` | c1 OR c2 | b counts as dependent? | Example / test |
|---|---|---|---|---|---|---|---|
| 1 | NULL | NULL | F | NULL | **NULL → F** | no | later **consume** of a purchase — UT-KD-01 (**D-A1-01**) |
| 2 | 'x' | NULL | T | NULL | T | yes | later **transfer** of a purchase — UT-BR04-06 |
| 3 | NULL | 'y' | F | NULL | NULL → F | no | consume after a transfer, undo of the transfer — UT-BR04-19 |
| 4 | 'x' | 'y' | T | T | T | yes | second transfer after a first one — UT-BR04-18 |
| 5 | 'y' | 'y' | T | F | T | yes (but the correlated partner is undone first via M4) | — |

c2 can never make the disjunction true on its own (it is NULL whenever c1 is F), so **c2 has no independent
effect — an MC/DC pair for c2 does not exist.** That is the white-box symptom of D-A1-01: the author meant
"any later booking on this stock entry", but the expression only means "any later *correlated* booking".
The custom mutator `DependentBookingFilterRemoval` deletes the whole parenthesis; see `mutation.md`.

---

## M8 — other compound decisions in scope

| Location | Decision | Conditions | MCC rows (feasible) → tests | MC/DC pairs |
|---|---|---|---|---|
| AddProduct L148 | `$locationId !== null && !LocationExists($locationId)` | N, ¬E | (F,–) UT-BR02-06 · (T,F) UT-BR02-05 · (T,T) UT-FR03-04/-05 | N: (F,–)↔(T,T) masking; ¬E: (T,F)↔(T,T) UC |
| ConsumeProduct L377 | same | N, ¬E | (F,–) UT-FR05-01 · (T,F) UT-BR01-11 · (T,T) UT-FR08-01 | as above |
| AddProduct L182 | `type === purchase \|\| inventory-correction \|\| self-production` | P, I, S (mutually exclusive ⇒ only 4 feasible rows) | (T,–,–) UT-FR01-03 · (F,T,–) UT-FR01-04 · (F,F,T) UT-FR01-05 · (F,F,F) UT-FR03-03 | each condition vs (F,F,F) |
| ConsumeProduct L401 | `type === consume \|\| inventory-correction` | Cn, I | (T,–) UT-FR05-01 · (F,T) UT-FR05-04 · (F,F) UT-FR05-05 | Cn and I each vs (F,F) |
| ConsumeProduct L435 | `$allowSub && $entry->product_id != $productId` | a, d | (F,–) UT-FR05-01 · (T,F) UT-FR05-14 · (T,T) UT-FR05-12; (F,T) infeasible: without substitution only own entries are fetched | d: UC (T,F)↔(T,T); a: masking (F,–)↔(T,T) |
| ConsumeProduct L473 | `$allowSub && product_id != $productId && $conversion != null` | a, d, cv | (F,–,–) UT-BR01-09 · (T,T,T) UT-FR05-12 · (T,T,F) UT-FR05-13 · (T,F,–) UT-FR05-15 | cv: UC -12↔-13; d: -12↔-15 masking; a: masking |
| AddProduct L225 / L278 | label printer `FLAG && RUN_SERVER` (`$labelType == 1 &&` …) | constants | only (F,–) feasible in-process | **out of scope** — see `coverage.md` §3 |

The two label-printer decisions are not analysed further: both depend on configuration constants whose
"true" case calls an external webhook and writes to `php://stderr` (which PHPUnit treats as an error in a
separate process). They are excluded from the coverage target and from mutation (`infection.json5`).
