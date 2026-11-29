# Area 1 — Static analysis with SonarQube

Owner: Member 1 (23I-0053)

## How it was run

* **Server:** SonarQube Community Build **26.11.0.134175**, started as a throw-away service container in GitHub Actions (`sonarqube:community`). No external account is needed. `tests/team/ci/sonar_setup.sh` waits for the server, replaces the default admin password, creates an analysis token and installs our quality gate from `tests/team/ci/thresholds.json`.
* **Scanner:** `sonarsource/sonar-scanner-cli` (Docker), configured by `sonar-project.properties`.
  * Sources: `app.php`, `routes.php`, `controllers/`, `helpers/`, `middleware/`, `services/`, `public/viewjs/`, `public/js/`, `public/css/`.
  * Excluded: third-party code in `packages/`, `public/packages/` and `node_modules/`.
  * Test sources: `tests/team/`.
* **Workflows:**
  * Baseline (unmodified upstream commit `146f73a`): `.github/workflows/sonar-baseline.yml`, run manually. Evidence is in [`docs/sqe/evidence/area1/sonar-baseline/`](../evidence/area1/sonar-baseline/sonar-report.md).
  * Every pull request and every push to `main`: the `sonarqube` job in `.github/workflows/ci.yml`, which also imports our PHPUnit Clover coverage. Each run uploads the `sonar-report` artifact.
* **Report export:** `tests/team/ci/sonar_admin.py report` reads the project measures, the issue facets and the gate status from the SonarQube Web API and writes `build/sonar/sonar-report.{json,md}`.
* **Per-function complexity:** a side project (`grocy-sqe-complexity`) analyses `services/StockService.php` with a copy of the default PHP profile. In that copy, rule `php:S1541` ("functions should not be too complex") is activated with threshold 1, so SonarQube reports the cyclomatic complexity of every function.

## Baseline metrics (upstream code, before our changes)

| Metric | Whole project | `services/StockService.php` | What it shows |
|---|---|---|---|
| Lines of code (`ncloc`) | 26,286 | 1,585 | Size. StockService is the largest service and holds all stock business rules. |
| Functions / files | 1,912 / 169 | 37 / 1 | |
| Cyclomatic complexity | 4,467 | 253 | Number of independent paths, so the minimum number of tests for full branch coverage. StockService averages 6.8 per function, but its rule functions are far higher (table below). |
| Cognitive complexity | 4,378 | 367 | How hard the code is to understand (nesting is penalised). StockService is 1.45× its cyclomatic value, which shows deep nesting in the rule functions. |
| Duplicated lines density | 13.6 % (4,187 lines, 326 blocks) | 0 % | High duplication project-wide, mostly in front-end view scripts (`public/viewjs`). It is a maintenance risk: a fix must be repeated in several copies. |
| Bugs | 15 | 0 | Reliability issues found by rules (listed below). 12 found without type information, plus 3 type-aware `javascript:S3403` findings (see "Measurement consistency"). |
| Vulnerabilities | 3 | 0 | Security issues found by rules. |
| Security hotspots | 0 | 0 | Code needing manual security review. |
| Code smells | 31 | 0 | Maintainability issues. |
| Technical debt (`sqale_index`) | 98 min (debt ratio ≈ 0.0 %) | 0 | Estimated time to fix all smells. Small compared with the code size. |
| Maintainability rating | A | A | Based on the debt ratio. |
| Reliability rating | **E** | A | Set by the worst bug severity. One or more blocker bugs make it E. |
| Security rating | **C** | A | Set by the worst vulnerability severity. |
| Coverage | 0.0 % (577 lines to cover) | 0.0 % | Grocy ships no automated tests. Coverage is gated only on the in-scope file (see `sonar.coverage.exclusions`). |

Issue breakdown (open): CODE_SMELL 31, BUG 15, VULNERABILITY 3. Severities: BLOCKER 32, MAJOR 17.

Most frequent rules:

| Rule | Count | Meaning |
|---|---|---|
| `javascript:S2703` | 29 | Implicitly declared global variables |
| `css:S4649` | 4 | Missing generic font family |
| `javascript:S3403` | 3 | Strict comparison of two values of different types, which is always false or always true (`public/js/grocy.js:363`, `public/viewjs/purchase.js:257,507`) |
| `php:S5911` | 2 | Catches a class that is not imported, so the exception is never caught (BLOCKER bugs in `WebhookRunner.php:33` and `FilesService.php:70`) |
| `php:S2077` | 2 | SQL built by string formatting |
| `javascript:S8786` | 2 | JavaScript rule (front-end view scripts) |
| `javascript:S9383` | 2 | Floating promise: no `await` or `.catch`, so errors are lost |
| `php:S1764` | 1 | Identical expressions on both sides of an operator |
| `php:S2245` | 1 | Pseudo-random generator used in a security context |

The detailed list (file, line, message) is in the evidence report.

### Cyclomatic complexity of the business-rule functions (SonarQube, rule `php:S1541`)

| Function | Line | SonarQube cyclomatic complexity |
|---|---|---|
| `AddProduct` (W1) | 112 | 29 |
| `ConsumeProduct` (W2) | 365 | 24 |
| `UndoBooking` (W1 + W2, BR-04) | 1485 | 22 |
| `OpenProduct` | 979 | 25 |
| `TransferProduct` | 1272 | 25 |
| `InventoryProduct` | 915 | 11 |

`AddProduct`, `ConsumeProduct` and `UndoBooking` are above SonarQube's default limit of 10 (the default rule threshold). They are the highest-risk functions in our scope, so they get the deepest white-box techniques (MCC/MC-DC and mutation; see `docs/sqe/test-management/risk-register.md`).

The hand calculation from the control-flow graph is compared with these values in [`cyclomatic.md`](cyclomatic.md).

## Measurement consistency (why the baseline was re-measured)

The first baseline run reported **12** bugs. The first gated run on `main` reported **15**, and the gate failed, although no upstream file had changed. The scanner log showed the cause:

* The baseline run found no `tsconfig.json`, so the JS analyser ran without type information.
* On `main` it found our Playwright `tests/team/e2e/tsconfig.json`, built a TypeScript program, and its type-aware rule `javascript:S3403` reported 3 more bugs in unchanged upstream JavaScript.

A gate is only valid if both sides are measured the same way. Both analyses therefore now use one pinned TypeScript program (`tests/team/ci/sonar-tsconfig.json`, set by `sonar.javascript.tsconfigPaths`), and the baseline was re-measured: 15 bugs, all other metrics unchanged. The first run is kept as evidence in [`sonar-baseline-v1-auto-tsconfig/`](../evidence/area1/sonar-baseline-v1-auto-tsconfig/sonar-report.md). The current baseline is in [`sonar-baseline/`](../evidence/area1/sonar-baseline/sonar-report.md).

## What the metrics mean for quality and risk

* **Complexity concentrates risk in our module.** Three of the six most complex functions are exactly the W1/W2 rule functions (complexity 22–29). Each one needs at least 22–29 test paths for full branch coverage. We aimed for 100 % branch coverage of these functions and checked the strength of the tests with mutation testing.
* **Reliability E is upstream technical risk, outside our module.** All 15 bugs are outside `StockService.php`. Rating E comes from 3 BLOCKER bugs: two `php:S5911` catches of non-imported exception classes (`helpers/WebhookRunner.php:33`, `services/FilesService.php:70`), which mean those errors escape the handler, and one `javascript:S2189` loop whose counter never changes (`public/js/grocy.js:471`). The other bugs are MAJOR: missing CSS generic font families, floating promises, a duplicate object key, and identical operands of `&&` (`FilesService.php:54`). We do not fix upstream bugs outside scope. The gate instead forbids *new* bugs (`bugs > 15` fails).
* **Security C** comes from 3 MAJOR vulnerabilities in code we do not change: SQL built by string formatting in `ApplicationService.php:90/94` (`php:S2077`, a table name taken from the schema, not from user input) and a non-cryptographic random generator in the demo-data generator (`php:S2245`, not used in production mode). The gate forbids a worse rating. Our dynamic security assessment (Area 3) adds findings that static rules cannot see, such as stack traces leaked in API error bodies.
* **Duplication of 13.6 %** is a maintainability risk in the views. The gate allows at most 14 %, so our changes cannot add copy-paste code.
* **Coverage 0 % at baseline** confirms that upstream has no tests and that every coverage number in this report comes from our suite.

## Quality-gate conditions derived from this baseline

See [`ci-quality-gate.md`](ci-quality-gate.md) for the full justification. In short:

| Condition | Fails when | Baseline |
|---|---|---|
| bugs | > 15 | 15 |
| vulnerabilities | > 3 | 3 |
| security_rating | worse than C | C |
| sqale_rating (maintainability) | worse than A | A |
| duplicated_lines_density | > 14 % | 13.6 % |
| coverage on in-scope file | below the threshold set from our unit evidence | 0 % |

## After our changes

«TBD: filled from the final `ci.yml` run — sonar-report artifact; table baseline vs final.»
