# Area 1 — Statement and branch coverage of the W1/W2 business logic

Owner: Member 1 (23I-0053). Tool chain: PHPUnit 13.4.8, php-code-coverage 14.5.2, Xdebug 3.5.3 in
`coverage` mode with **path coverage on** (`<coverage pathCoverage="true">` in `tests/team/unit/phpunit.xml`),
PHP 8.5.13, SQLite 3.53.4, Windows 11. Date of the final run: 2026-11-29 (118 tests, 326 assertions, 0 failures; `evidence/area1/coverage/phpunit-run.txt`).

Evidence (copied from `build/coverage/` after the final run):

| File | Content |
|---|---|
| `docs/sqe/evidence/area1/coverage/html/index.html` | HTML report (open `StockService.php.html`; branch/path views per method) |
| `docs/sqe/evidence/area1/coverage/clover.xml` | Clover (SonarQube input) |
| `docs/sqe/evidence/area1/coverage/cobertura.xml` | Cobertura with per-method `line-rate`, `branch-rate`, `complexity` |
| `docs/sqe/evidence/area1/coverage/coverage.txt` | PHPUnit text report |
| `docs/sqe/evidence/area1/coverage/methods.md`, `methods.json` | per-method table from `tests/team/unit/tools/method_coverage.php` |
| `docs/sqe/evidence/area1/coverage/check_coverage.txt` | output of the CI gate `tests/team/unit/check_coverage.py` |
| `docs/sqe/evidence/area1/coverage/junit.xml`, `phpunit-run.txt`, `../testdox.txt` | test results |

Command: `XDEBUG_MODE=coverage packages/bin/phpunit -c tests/team/unit/phpunit.xml`
(reports go to `build/coverage/`, the paths CI and SonarQube read).

## 1. What "line", "branch" and "path" mean here

* **Line** = executable PHP line executed by at least one test (php-code-coverage line data).
* **Branch** = an Xdebug *opcode branch*: a maximal straight sequence of opcodes between jumps (a basic block of
  the compiled function). Each `if`, each short-circuit operand of `&&`/`||`, each loop test starts a new branch.
  100 % branch coverage = every basic block of the method was executed. Because every operand of a compound
  condition is its own block, this also forces every simple condition to be *evaluated*; the true **and** false
  outcome of every condition is additionally shown by the MC/DC pairs in `mcdc.md`.
* **Path** = a complete entry-to-exit sequence of branches. With loops the number explodes (Xdebug enumerates at most
  4096 per function), so path coverage is reported but not targeted; basis paths are covered instead (`cyclomatic.md`).

## 2. Per-method results (final run)

| Method | Lines | Line % | Branches | Branch % | Paths | Path % | Uncovered lines |
|---|---|---|---|---|---|---|---|
| AddProduct (L112-305) | 90/110 | 81.82% | 51/59 | 86.44% | 2/4096 | 0.05% | 227,228,229,230,231,232,234,236,239,240,280,281,282,283,284,285,287,289,292,293 |
| ConsumeProduct (L365-524) | 84/84 | 100.00% | 49/49 | 100.00% | 3/4096 | 0.07% | - |
| UndoBooking (L1485-1668) | 112/112 | 100.00% | 47/47 | 100.00% | 22/231 | 9.52% | - |
| UndoTransaction (L1670-1683) | 5/5 | 100.00% | 6/6 | 100.00% | 2/4 | 50.00% | - |
| ProductExists (L1861-1865) | 2/2 | 100.00% | 1/1 | 100.00% | 1/1 | 100.00% | - |
| LocationExists (L1855-1859) | 2/2 | 100.00% | 1/1 | 100.00% | 1/1 | 100.00% | - |

Helpers called by the in-scope methods (not targeted):

| Method | Lines | Line % | Branches | Branch % | Paths | Path % | Uncovered lines |
|---|---|---|---|---|---|---|---|
| GetProductDetails (L755-819) | 50/52 | 96.15% | 5/7 | 71.43% | 2/5 | 40.00% | 759,786 |
| GetProductStockEntries (L866-887) | 10/10 | 100.00% | 7/7 | 100.00% | 5/8 | 62.50% | - |
| GetCurrentStock (L692-705) | 7/7 | 100.00% | 4/4 | 100.00% | 2/3 | 66.67% | - |
| CompactStockEntries (L1780-1826) | 15/19 | 78.95% | 18/21 | 85.71% | 1/37 | 2.70% | 1784,1819,1821,1822 |
| AddMissingProductsToShoppingList (L21-58) | 14/20 | 70.00% | 7/11 | 63.64% | 1/6 | 16.67% | 25,38,40,41,42,43 |
| GetMissingProducts (L742-753) | 5/5 | 100.00% | 4/4 | 100.00% | 1/3 | 33.33% | - |

**In-scope result.** ConsumeProduct, UndoBooking, UndoTransaction, ProductExists and LocationExists:
**100 % lines and 100 % branches.** AddProduct: **100 % of the in-scope lines (90/90)** and all 51 in-scope branches;
the raw figures (90/110 lines = 81.82 %, 51/59 branches = 86.44 %) include the label-printer blocks below.

Helpers that W1/W2 call but that are not targeted (reported for completeness): GetProductDetails, GetProductStockEntries,
GetCurrentStock, CompactStockEntries, AddMissingProductsToShoppingList — see the table. Their uncovered lines are
error paths that W1/W2 cannot reach (e.g. `GetProductDetails` L759 "product does not exist" is unreachable because
both callers check `ProductExists` first; `CompactStockEntries` L1784 is the `productId == null` call made only by
migration 0144, L1819–1822 the `catch`/rollback for a failing SQL statement).

## 3. Justified uncovered code in AddProduct (label printing)

| Lines | Code | Why not covered | Why that is acceptable |
|---|---|---|---|
| L225 (2nd operand), L227–240 | `if (GROCY_FEATURE_FLAG_LABEL_PRINTER && GROCY_LABEL_PRINTER_RUN_SERVER) { …webhook… }` inside the "label per unit" loop | `FEATURE_FLAG_LABEL_PRINTER` is `false` in `config-dist.php`; it is a PHP constant fixed per process | (1) label printing is not part of W1/W2 (test basis §7: printing/barcode plugins out of scope); (2) the true case calls `WebhookRunner::run()`, an HTTP POST to an external label server; (3) `WebhookRunner` writes "Running Webhook…" to `php://stderr`, which PHPUnit's separate-process runner treats as a test error, so the separate-process technique used for the freezing flag does not work here without changing upstream code |
| L278 (2nd/3rd operand), L280–293 | `if ($stockLabelType == 1 && GROCY_FEATURE_FLAG_LABEL_PRINTER && GROCY_LABEL_PRINTER_RUN_SERVER) { …webhook… }` | same | same |

These are **20 executable lines and 8 Xdebug branches** (b252, b255, b279, b289, b360, b363, b387, b397 in the raw
data). They are excluded from the coverage gate (`--exclude-lines AddProduct:227-240,AddProduct:280-293`) and from
mutation (`infection.json5` ignore `AddProduct::22[5-9]` … `29[0-4]`). Everything else in AddProduct, including the
`$stockLabelType == 1` operand and the "label per unit" loop itself (UT-FR01-06/07), is covered.

The freezing feature flag (L157), the other configuration constant inside a business rule, **is** covered both
ways: A = false runs in a separate PHP process (`FreezingFeatureFlagOffTest`, UT-BR02-07).

## 4. Whole-file figure (for context only)

`StockService.php` as a whole: lines 61.70 % (614/995), branches 50.89 % (257/505), paths 0.25 % (45/18000), methods 9/37 fully covered (from `coverage.txt`). The rest of the file (shopping list, barcode
lookup, inventory, open/transfer as actions, merge/copy) is outside the W1/W2 scope.
