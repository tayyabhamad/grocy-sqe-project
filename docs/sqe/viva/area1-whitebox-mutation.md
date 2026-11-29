# Viva guide — Area 1: white-box unit testing and mutation analysis

Owner: Member 1 (23I-0053). This page is the "how do I defend it" sheet. Details are in
`docs/sqe/area1/` (unit-tests.md, coverage.md, mcdc.md, cyclomatic.md, mutation.md, ci-thresholds.md) and the
raw outputs in `docs/sqe/evidence/area1/`.

## 1. What I built, in one minute

* A **PHPUnit 13 suite** (`tests/team/unit/`) that calls Grocy's real `StockService` methods directly — no HTTP,
  no browser — on a **freshly migrated SQLite database for every test**. Scope = the business logic that W1
  (purchase) and W2 (consume) execute: `AddProduct`, `ConsumeProduct`, `UndoBooking`, `UndoTransaction` and the
  helpers `ProductExists`, `LocationExists`.
* **Coverage with Xdebug path/branch mode**: 100 % line and 100 % branch for ConsumeProduct, UndoBooking,
  UndoTransaction and the helpers; AddProduct is 100 % outside the label-printer blocks, which are justified as
  out of scope (feature flag off by default, external webhook).
* **Black-box techniques applied at unit level** to BR-01…BR-04: EP, 3-point BVA, decision tables, state
  transitions; every test has an ID (UT-BRxx-nn / UT-FRxx-nn) mapped to FR/BR.
* **MCC tables and MC/DC pairs** for every compound decision of the critical code (`mcdc.md`).
* **Cyclomatic complexity by hand** for `UndoBooking`: CFG with 43 nodes / 63 edges → V(G) = 22, equal to the
  tool value (`cyclomatic.md`).
* **Mutation testing with Infection 0.35** restricted to those methods, **4 custom business-rule mutators**, 15+
  surviving mutants analysed one by one, tests added, MSI before/after (`mutation.md`).
* **5 real defects** (D-A1-01 … 05), each with a failing "known-defect" test and a probe output.

### Key numbers (all from saved runs in `docs/sqe/evidence/area1/`)

| What | Value |
|---|---|
| Unit tests (default run) | 118 tests (117 at the coverage run + UT-MK-11), 0 failures; 5 known-defect tests fail on purpose |
| Coverage, ConsumeProduct / UndoBooking / UndoTransaction / ProductExists / LocationExists | 100 % lines, 100 % branches (84/84 & 49/49, 112/112 & 47/47, 5/5 & 6/6, 2/2 & 1/1, 2/2 & 1/1) |
| Coverage, AddProduct | 90/110 lines (81.82 %), 51/59 branches (86.44 %) raw; 90/90 lines without the 20 label-printer lines |
| Cyclomatic complexity UndoBooking | N = 43, E = 63, V(G) = 22 = 21 predicates + 1 = php-code-coverage CCN 22 |
| Mutation baseline → final | 340 mutants; MSI 92.94 % (24 escaped, 2 time-outs) → 97.06 % (10 escaped: 9 equivalent + 1 killed later by UT-MK-11) |
| Custom operators | 4 (TareWeightTermRemoval 5 mutants, UndoneGuardRemoval 4, LocationFilterRemoval 3, DependentBookingFilterRemoval 1) |
| Defects | D-A1-01 (S2/P1, A-02 confirmed), D-A1-02 (S2), D-A1-03, D-A1-04, D-A1-05 (S3) |

## 2. How the test harness works (be ready to draw this)

1. `tests/team/unit/bootstrap.php` only loads Composer.
2. Each test's `setUp()` calls `GrocyTestEnvironment::boot()` once per process. It defines what
   `public/index.php` + `app.php` would define: `GROCY_DATAPATH` (a private temp folder per process),
   `GROCY_USER_ID = 1` (the migration-created admin), then `require config-dist.php` so `Setting()` defines all
   `GROCY_*` constants with their defaults.
3. Golden DB: the first process runs `DatabaseMigrationService::MigrateDatabase()` (all 258 migrations, ≈2 s)
   and caches the result in `%TEMP%/grocy-sqe-unit/golden-<hash>.db` (hash of the migration files + SQLite version).
4. `freshDatabase()` before every test: reset the static singletons by reflection (`DatabaseService::$DbConnection`,
   `$DbConnectionRaw`, `$instance`, `BaseService::$Instances`, `UsersService::$UserSettingsCache`,
   `LocalizationService::$InstanceMap`), then copy the golden DB over `grocy.db`. ⇒ every test starts from the
   same empty, migrated state; tests are independent and can run in any order (Infection runs them in random order).
5. `Fixtures` inserts synthetic rows (products with/without tare, freezer/non-freezer locations, inactive product,
   sub products, QU conversions). Nothing comes from real data.

Why lazy boot and not in the bootstrap? So that a test class running in a **separate process** can define a
different constant first: `FreezingFeatureFlagOffTest` sets `GROCY_FEATURE_FLAG_STOCK_PRODUCT_FREEZING = false`
(MC/DC row A = false). PHPUnit merges the child's coverage.

## 3. Commands (run from the repository root)

```bash
# Windows Git Bash: export PATH="/e/Fast_University/Semester 6/SQE/Final_Project/tools/php:$PATH"
packages/bin/phpunit -c tests/team/unit/phpunit.xml --no-coverage --testdox        # fast run (~20-30 s)
XDEBUG_MODE=coverage packages/bin/phpunit -c tests/team/unit/phpunit.xml          # + coverage (~2 min) -> build/coverage/
php tests/team/unit/tools/method_coverage.php build/coverage/coverage.cov          # per-method line/branch/path table
python3 tests/team/unit/check_coverage.py --min-line 100 --min-branch 100 \
  --methods AddProduct:100:86,ConsumeProduct,UndoBooking,UndoTransaction,ProductExists,LocationExists \
  --exclude-lines AddProduct:227-240,AddProduct:280-293                            # CI gate
packages/bin/phpunit -c tests/team/unit/phpunit.xml --no-coverage --group known-defect   # 5 defect tests, FAIL on purpose
php tests/team/unit/tools/defect_probe.php                                         # actual behaviour of each defect
XDEBUG_MODE=coverage packages/bin/infection -c tests/team/mutation/infection.json5 --threads=4 --only-covering-test-cases
```

(On Windows `packages/bin/phpunit` is run as `php packages/bin/phpunit …`.)

## 4. How to explain the assertions

* **Shared-record assertions.** After every successful action I check both halves of the shared record:
  `stock` rows (amount, due date, location, stock_id) and the `stock_log` booking (type, amount sign,
  transaction id, same stock_id). `journalBalance()` = sum of active purchase/consume/correction bookings must
  equal `stockAmount()` — this invariant is exactly what D-A1-01 breaks.
* **Rejection assertions** use `assertRejectedWithoutChange()`: it checks the exact exception message **and** that
  the product's stock rows and journal are byte-for-byte unchanged afterwards (FR-03/FR-06 say "no stock change").
* **BVA tests** use the smallest step Grocy accepts (4 decimals, `stock_decimal_places_amounts = 4`), so "just
  below / at / just above" are e.g. −0.0001 / 0 / 0.0001 and 9.9999 / 10 / 10.0001.
* **Dates** are compared with `date('Y-m-d', strtotime('+N days'))` computed at test time (same formula as the code).
* **Known-defect tests** assert the *expected* behaviour from the requirements, so they fail on 4.7.1; they are
  in group `known-defect`, excluded in `phpunit.xml`, so CI stays green while the defect stays visible.

## 5. Likely examiner questions — short answers

1. **Why unit tests on a service that hits a database — isn't that integration?** The unit is the service method's
   business logic; SQLite is an embedded file, created fresh per test in milliseconds, so it acts as a deterministic
   in-process fake. There is no network, no web server, no shared state between tests.
2. **How do you isolate tests?** New copy of the golden DB + reset of all static singletons before every test.
   Infection runs the tests in random order and in parallel processes; they pass.
3. **What does 100 % branch coverage mean here?** php-code-coverage's "branch" is an Xdebug opcode branch (a basic
   block between jumps). 100 % = every block executed at least once. That is stronger than statement coverage,
   but not the same as covering every *edge*; the MC/DC tables give the true/false outcome of each condition.
4. **Why is path coverage so low?** Paths through loops explode (Xdebug enumerates up to 4096 per function); full
   path coverage is infeasible for loops and not a target. Basis paths (V(G) = 22) are covered instead.
5. **What's not covered and why is that OK?** The label-printer blocks of AddProduct (L227–240, L280–293): feature
   flag `LABEL_PRINTER` is off by default, the code posts to an external webhook and writes to `php://stderr`,
   and label printing is outside W1/W2. 20 lines / 8 branches, documented in `coverage.md`.
6. **MCC vs MC/DC?** MCC = all 2ⁿ combinations of conditions; MC/DC = each condition shown to independently change
   the outcome with a pair of tests — n+1 tests minimum instead of 2ⁿ. I derived the pairs from the MCC table.
7. **How did you test a constant feature flag?** Separate PHP process (`#[RunTestsInSeparateProcesses]`) that
   defines the constant as `false` before Grocy's config is loaded.
8. **What are masked / infeasible rows?** Masked: short-circuit means a later condition is never evaluated, so rows
   that differ only there are the same execution. Infeasible: impossible data, e.g. "no location but freezer", or
   "exact-amount tare purchase that is ≤ tare + stock" (amount > 0 is already enforced).
9. **V(G) = 22 — what does it tell you?** 22 linearly independent paths; the minimum number of tests for basis-path
   coverage; > 10 ⇒ high risk/refactoring candidate (one long if/elseif chain on the transaction type).
10. **What is MSI vs covered MSI?** MSI = killed / all mutants; covered MSI = killed / mutants on code that tests
    execute. Uncovered mutants lower MSI only.
11. **What is an equivalent mutant? Give one.** A change that cannot alter observable behaviour, e.g. changing
    `if ($amount <= tare + stock)` to `<` on the exact-amount path where the amount is always strictly greater.
12. **Why custom mutators?** Grocy encodes BR-04 and the per-location limit in SQL strings passed to LessQL; no
    built-in operator touches string literals. My operators remove the `undone = 0` guard, the
    `AND location_id = :2` filter, the tare term, and the correlation filter of the dependent-bookings query.
13. **The `DependentBookingFilterRemoval` mutant survives — is that bad?** It is the *fix* for D-A1-01. It survives
    because no regular test pins the defective behaviour; the known-defect test UT-KD-01 kills it. That is the
    expected result and an argument that the fix is safe for all other tests.
14. **How did you prove A-02?** UT-KD-01 + probe: purchase 10, consume 4, undo purchase → accepted, stock 0, active
    journal −4. Root cause is SQL three-valued logic: `correlation_id != NULL` is NULL.
15. **Why not mock the DB?** The rules (FIFO order, per-location sums, dependent bookings) live in SQL views and
    queries; a mock would test my assumptions, not Grocy.
16. **What is a "stillborn" mutant and did you have one?** A mutant that breaks the program so badly that any test
    reaching it fails (here: an SQL string with fewer placeholders than bound parameters → PDO "Invalid parameter
    number"). Version 1 of two of my SQL operators did that; version 2 keeps the placeholder
    (`AND (location_id = :2 OR 1 = 1)`), so the mutant is killed only by a real rule assertion — e.g. the BVA test
    UT-BR01-13 kills the location-agnostic consume limit.
17. **Why is MSI not 100 %?** The 9 remaining survivors are equivalent (e.g. `strtotime('30 days')` equals
    `strtotime('+30 days')`; a default label type −1 behaves like 0). Killing them is impossible by definition.
18. **How does this run in CI on Linux?** No Windows paths in code: temp dir from `sys_get_temp_dir()`, paths built
    with `dirname(__DIR__, n)`. PHP 8.5 via setup-php with pdo_sqlite + Xdebug; commands in `ci-thresholds.md`.
