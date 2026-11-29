# Area 1 — Recommended CI thresholds and commands

Owner: Member 1 (23I-0053). All numbers below come from the runs saved in `docs/sqe/evidence/area1/`
(see `coverage.md` and `mutation.md`). Thresholds are set **at or just below the measured value** so that any
regression fails the build, while equivalent mutants and justified exclusions do not.

## 1. Recommended thresholds

| Gate | Measured (final run) | Threshold | Justification |
|---|---|---|---|
| Unit tests | 118 tests, 0 failures (known-defect group excluded) | 100 % pass | business-rule tests must never fail; known defects are tracked in their own group |
| Line coverage — ConsumeProduct, UndoBooking, UndoTransaction, ProductExists, LocationExists | 100 % | **100 %** | fully reachable code, achieved; any new uncovered line is a missing test |
| Branch coverage — same methods | 100 % | **100 %** | same |
| Line coverage — AddProduct, label-printer lines L227–240 / L280–293 excluded | 100 % (90/90 without the 20 label lines; 90/110 = 81.82 % raw) | **100 %** with `--exclude-lines` | exclusion justified in `coverage.md` §3 |
| Branch coverage — AddProduct (raw) | 86.44 % (51/59, the 8 missing branches are all label printing) | **86 %** | Cobertura has no per-branch lines, so the label-printer branches cannot be excluded; 86 % = 51/59 floored |
| Line coverage, whole `StockService.php` | 61.70 % lines, 50.89 % branches (whole file) | not gated | other actions are out of the W1/W2 scope (other areas test them via the API) |
| MSI (in-scope mutants) | 97.06 % (330 of 340 detected; baseline 92.94 %) | **97 %** | floor of the final value; the 9 remaining escapes that are not fixed by UT-MK-11 are equivalent (mutation.md §4), so a drop below 97 % means a real new survivor |
| Covered MSI | 97.06 % (mutation code coverage 100 %) | **97 %** | same; MSI = covered MSI because no in-scope mutant is uncovered — a gap between them would mean untested code |

## 2. Exact commands for CI (Linux, repository root)

Environment: `shivammathur/setup-php@v2` with `php-version: '8.5'`, `extensions: pdo_sqlite, sqlite3, gd, intl,
mbstring, fileinfo, curl, openssl, zip`, `coverage: xdebug`; `composer install --no-interaction`
(installs PHPUnit 13 and Infection 0.35 from `require-dev`; `autoload-dev` maps the test support classes).

```bash
# 1. unit tests + coverage (writes build/coverage/{clover.xml,cobertura.xml,junit.xml,html/,coverage.cov,coverage.txt})
XDEBUG_MODE=coverage packages/bin/phpunit -c tests/team/unit/phpunit.xml

# 2. per-method coverage gate (Python 3 stdlib)
python3 tests/team/unit/check_coverage.py --report build/coverage/cobertura.xml \
  --min-line 100 --min-branch 100 \
  --methods AddProduct:100:86,ConsumeProduct,UndoBooking,UndoTransaction,ProductExists,LocationExists \
  --exclude-lines AddProduct:227-240,AddProduct:280-293

# 3. optional: readable per-method table (line / branch / path) for the job summary
php tests/team/unit/tools/method_coverage.php build/coverage/coverage.cov build/coverage/methods.json

# 4. mutation testing (writes build/mutation/{infection.log,infection.html,infection.json,summary.log,per-mutator.md})
XDEBUG_MODE=coverage packages/bin/infection -c tests/team/mutation/infection.json5 \
  --threads=max --only-covering-test-cases --no-progress \
  --min-msi=97 --min-covered-msi=97 --logger-github

# 5. informational, must not fail the build: the known-defect tests (expected to FAIL until D-A1-01..05 are fixed)
packages/bin/phpunit -c tests/team/unit/phpunit.xml --no-coverage --group known-defect || true
```

SonarQube reads `build/coverage/clover.xml` (`sonar.php.coverage.reportPaths`) and `build/coverage/junit.xml`
(`sonar.php.tests.reportPath`).

## 3. Notes for the pipeline

* Duration on the team laptop (Windows, 4 threads): unit suite ≈ 16 s without coverage, ≈ 80 s with path coverage;
  Infection ≈ 6 min with 8 threads (5 m 49 s for the final run, `evidence/area1/mutation/final/console.txt`). Path coverage is what makes the coverage run slow; if CI time matters, drop
  `pathCoverage="true"` for PR builds — branch numbers then disappear from Cobertura, so keep it on the main branch.
* `XDEBUG_MODE=coverage` is required: Xdebug is installed with `xdebug.mode=off`.
* The golden DB is cached in the runner's temp dir; the first test process builds it (≈ 2 s).
* No step depends on a running Grocy server or a port.
