# Requirements traceability matrix — FR-01…FR-11, BR-01…BR-04

| Item | Value |
|---|---|
| Version | 1.1 — 2026-11-29 (built from the final runs that are stored as evidence; after-fix counts added in §2) |
| Requirements | [00-test-basis.md](../00-test-basis.md) §2–3: R = {FR-01…FR-11, BR-01…BR-04}, \|R\| = 15 |
| Test sources | Unit: [../area1/unit-tests.md](../area1/unit-tests.md), run [testdox.txt](../evidence/area1/testdox.txt) (118 passed) and [known-defect-tests.txt](../evidence/area1/known-defect-tests.txt) (UT-KD-01…05: 4 failed, 1 error, all expected). API: [../area2/api-testing.md](../area2/api-testing.md), [../area2/api-coverage.md](../area2/api-coverage.md), run `evidence/area2/run-final/` (365 = 277 passed + 88 xfailed); per-requirement counts come from the tags in `test-results/case-results.json`. Use cases: [../usecases/README.md](../usecases/README.md), [../usecases/automation.md](../usecases/automation.md), run [junit-e2e.xml](../evidence/e2e/junit-e2e.xml) (41 = 35 passed + 6 expected failures). Non-functional: [../area3/usability.md](../area3/usability.md) (8 Playwright tests: 4 pass + 4 expected failures, plus axe/Lighthouse audits), [../area3/security.md](../area3/security.md) (access matrix AC-01…AC-20: 19 match / 1 mismatch; controls SC-01…SC-10: 4 meet / 6 do not; ZAP passive; dependency audit), [../area3/performance.md](../area3/performance.md) (k6 R1–R4 all PASS; recovery pytest: 3 passed + 2 xfailed) |
| Risks | Risks whose "Refs" column in [risk-register.md §3.1](risk-register.md) names the requirement. PR-12 (dependencies) and PR-14 (SQLite, ENV-01) apply to all requirements and are not repeated per row |
| Defects | DEFs from [../defects/defect-log.md](../defects/defect-log.md) whose "Linked FR/BR" field lists the requirement. DEF-06 (ENV-01, platform) affects every requirement and is not repeated per row |
| Notation | *(pass)* = passed in the final run. *xfail → DEF-nn* = expected failure (`xfail(strict=True)`, `test.fail()`, PHPUnit group `known-defect`) that documents an open defect. Per [gqm.md §3.3](gqm.md) it counts as **failed** in the pass rate. "API n/m" = API tests tagged with the requirement that passed / xfailed |

**Status values.** *covered-pass*: at least one passing test, no expected-fail test traced to the requirement, and no
open DEF linked. *covered-with-known-defect*: at least one passing test, plus an open linked DEF or at least one
expected-fail test traced to the requirement.

**Caveat on API counts.** Area 2's generated cases inherit every requirement tag of their operation. For example, a
`PUT …/add` method probe is tagged FR-01…FR-04, FR-10 and BR-01. The xfail counts per requirement therefore include
defects that do not concern that requirement's rule. The named hand-written tests in each cell are the
rule-specific evidence.

## 1. Matrix

| Req | Unit tests (PHPUnit) | API tests (pytest) | Use-case tests (Playwright E2E) | Usability / accessibility | Security | Performance / recovery | Linked risks | Linked defects | Status |
|---|---|---|---|---|---|---|---|---|---|
| **FR-01** purchase stores entry + booking | UT-FR01-01…09, UT-BR01-01, UT-MK-03 *(pass)* | **API 67/41.** API-EP/BVA/CT/REQ/AUTH/ROLE-ADD-*, API-DT-BR02-*, API-XW-01/02/06, API-RR-11, API-SEC-09 *(pass)*; API-DUP-01 xfail → DEF-07, API-RR-07 → DEF-12, API-RR-09 → DEF-25, API-METH-ADD-PUT → DEF-26 | UC-01-MAIN, UC-01-ALT1…3, UC-02-ALT2, UC-05-MAIN, UC-06-MAIN *(pass)* | T1 *(pass)*; T4 xfail → DEF-17; T7 xfail → DEF-09; audit `/purchase` (10 axe rules) | AC-03…AC-07, SC-08 *(pass)*; SC-04 fail → DEF-26 | recovery `test_w1_…_observed_behaviour`, `test_transient_lock_…` *(pass)*; `test_w1_…_is_atomic_…` xfail → DEF-08 | PR-08, PR-09, PR-10, PR-11 | DEF-07, -08, -09, -10, -12, -17, -18, -20, -21, -22, -24, -25, -26 | covered-with-known-defect |
| **FR-02** default due date | UT-BR02-01…13 *(pass)* | **API 97/38.** API-DT-BR02-01…36 + X1, X2 *(38 pass)*; the 38 xfails are generated add cases that carry the FR-02 tag | UC-01-ALT1, UC-01-ALT2 *(pass)* | DEF-18 recorded from T1's focus-order data (not a failing test) | — | — | PR-02 | DEF-18, -21 | covered-with-known-defect |
| **FR-03** invalid purchase rejected | UT-FR03-01…05, UT-BR01-02…04, UT-MK-01 *(pass)*; UT-KD-03 fail → DEF-12 | **API 65/42.** API-RR-01/02/06, API-SEC-01, generated invalid-class add cases *(pass)*; API-RR-07 xfail → DEF-12; API-SEC-02/04/10 → DEF-05; API-EP-ADD-AMT-I-TYPE-* → DEF-13 | UC-01-EXC1, UC-01-EXC2, UC-05-EXC1 *(pass)*; UC-05-EXC2 xfail → DEF-15 | — | — | — | PR-01 | DEF-05, -12, -13, -32 | covered-with-known-defect |
| **FR-04** tare weight gross → net | UT-BR03-01…23, UT-MK-04 *(pass)*; UT-KD-04 fail → DEF-04 | **API 66/38.** API-DT-BR03-P1…P5, C1–C3, C5–C9 *(pass)*; the xfails are generated add cases with the FR-04 tag (API-DT-BR03-C4 → DEF-04 is tagged BR-03/FR-05) | UC-05-MAIN, ALT1…3, EXC1, EXC3, EXC4 *(pass)*; UC-05-EXC2 xfail → DEF-15 | — | — | — | PR-03 | DEF-04, -15 | covered-with-known-defect |
| **FR-05** consume FIFO + booking | UT-FR05-01…15, UT-MK-02/05/06 *(pass)*; UT-KD-05 error → DEF-27 | **API 69/29.** generated CON/ENT cases, API-ST-03/08, API-XW-01/02/04/06/08 *(pass)*; API-DUP-02 xfail → DEF-07; API-DT-BR03-C4 → DEF-04; API-EP-CON-TTYPE-* → DEF-23 | UC-02-ALT3, UC-03-MAIN, UC-03-ALT1/2, UC-04-MAIN, UC-05-ALT1…3, UC-06-ALT2 *(pass)* | T2, T8 *(pass)*; audit `/consume` (11 → 0 axe rules after the screen fix) | AC-08, AC-09 *(pass)*; SC-04 fail → DEF-26 | recovery `test_w2_…_observed_behaviour` *(pass)*; `test_w2_…_is_atomic_…` xfail → DEF-08 | PR-02, PR-05, PR-08, PR-09, PR-10, PR-11, PR-13 | DEF-07, -08, -09, -10, -20, -21, -23, -24, -26, -27 | covered-with-known-defect |
| **FR-06** consume > stock rejected | UT-FR06-01/02, UT-BR01-08…13 *(pass)*; UT-KD-02 fail → DEF-03 | **API 52/21.** API-RR-03/04/05/12, API-DUP-05, API-XW-01/07, BVA dynamic max 9.99/10/10.01 *(pass)*; API-RR-13 xfail → DEF-03 | UC-03-EXC1, UC-03-EXC3, UC-04-EXC1, UC-05-EXC4 *(pass)*; UC-03-EXC3-D xfail → DEF-16; UC-04-EXC2 xfail → DEF-03 | T2 *(pass)*; T3 xfail → DEF-16 | SC-05 *(pass)* | — | PR-01, PR-11 | DEF-03, -13, -16, -33 | covered-with-known-defect |
| **FR-07** spoiled flag | UT-FR07-01 *(pass)* | **API 45/20.** consume cases with `spoiled` true/false *(pass)*; API-EP-CON-SPOIL-I-TYPE-STRING-INSTEAD-OF-BOOLEAN xfail → DEF-21; API-EP-CON-SPOIL-I-TYPE-ARRAY → DEF-13; other consume cases with the FR-07 tag | UC-04-ALT2 *(pass)* | — | — | — | PR-13, PR-15 | — in the log's FR links; test level: DEF-13, -21 (invalid `spoiled` input) | covered-with-known-defect |
| **FR-08** location / specific entry | UT-FR08-01/02, UT-BR01-11…13 *(pass)*; UT-KD-02 fail → DEF-03 | **API 48/22.** API-RR-04, API-XW-07/08, `location_id` / `stock_entry_id` classes *(pass)*; API-RR-13 xfail → DEF-03; API-RR-08 → DEF-34 | UC-04-MAIN, UC-04-ALT1, UC-04-EXC1 *(pass)*; UC-04-EXC2 xfail → DEF-03 | — | — | — | PR-05, PR-13 | DEF-03, -21, -34 | covered-with-known-defect |
| **FR-09** undo booking / transaction | UT-BR04-01…24, UT-MK-07/08/11 *(pass)*; UT-KD-01 fail → DEF-01 | **API 57/6.** API-ST-01/02/03/05/06/07/08, API-DUP-03/04, API-XW-04/05, BKG/TRX/UNB/UNT cases *(pass)*; API-ST-04, API-XW-03 xfail → DEF-01; API-METH-*-PUT → DEF-26 | UC-02-MAIN, UC-02-ALT1…3, UC-02-EXC1/2, UC-06-EXC2 *(pass)*; UC-02-EXC3 xfail → DEF-01 | audit `/stockjournal` (row-menu `button-name` → DEF-11) | AC-13, AC-14 *(pass)*; SC-10 fail → DEF-02 | recovery W1 clean-up undo of the orphan (HTTP 204) *(pass)* | PR-04, PR-09 | DEF-01, -02, -08, -11 | covered-with-known-defect |
| **FR-10** permissions, HTTP 403 | — (permission checks are in the controllers, outside the white-box scope, unit-tests.md §1) | **API 134/62.** API-AUTH-* (24), API-ROLE-* (16), API-ST-10, API-XW-06, API-SEC-05/07 *(pass)*; API-SEC-03 xfail → DEF-05; API-SEC-06 → DEF-36 | UC-06-MAIN, UC-06-ALT1, UC-06-EXC1/2/3 *(pass)*; UC-06-EXC1-D xfail → DEF-14/DEF-16; UC-06-EXC3-D xfail → DEF-05 | T6 *(pass)*; T5 xfail → DEF-19 | AC-01, -02, -10, -11, -13, -16…-20, SC-07 *(pass)*; AC-12 mismatch → DEF-14; SC-03 → DEF-05; SC-09 → DEF-30 | — | PR-06, PR-07 | DEF-05, -14, -16, -19, -30, -36 | covered-with-known-defect |
| **FR-11** read current stock | UT-FR01-01, UT-FR05-01 *(pass)* | **API 46/12.** PROD/ENT/BKG/TRX cases, API-DUP-06, API-XW-01 *(pass)*; API-EP-ENT-PID-I-* xfail → DEF-35; API-EP-PROD-PID-I-TYPE-NON-NUMERIC-STRING → DEF-13 | API read-back in every UC test; per README: UC-01 (all), UC-02-MAIN, UC-03-MAIN, UC-04-ALT2, UC-05 (all), UC-06-ALT1/2 *(pass)* | T1 *(pass)*; audits `/stockoverview` (manager, clerk), `/stockjournal` | AC-02, AC-15 *(pass)*; SC-10 fail → DEF-02 | k6 R1–R4 on `GET /api/stock/products/1` (attempt 3, idle machine): p95 13.2 / 13.3 / 59.1 / 320.0 ms, 0 failures (checks, gqm §3.3) | PR-15 | DEF-02, -10, -11, -28, -35 | covered-with-known-defect |
| **BR-01** amount > 0 and ≤ stock | UT-BR01-01…13, UT-FR06-01/02 *(pass)*; UT-KD-02 fail → DEF-03; UT-KD-05 error → DEF-27 | **API 111/59.** amount BVA (exclusive min 0; dynamic max = stock), API-RR-01/03/12, API-DUP-05, API-XW-01 *(pass)*; API-RR-13 xfail → DEF-03 | UC-01-EXC1, UC-03-ALT1, UC-03-EXC1/2, UC-04-EXC1, UC-05-EXC1/3/4 *(pass)*; UC-04-EXC2 xfail → DEF-03 | T2, T8 *(pass)*; T3 xfail → DEF-16; T7 xfail → DEF-09 | SC-05 *(pass)* | — | PR-01 | DEF-03, -09, -13, -16, -27, -33 | covered-with-known-defect |
| **BR-02** due-date decision | UT-BR02-01…13 (UT-BR02-07 in a separate process) *(pass)* | **API 38/0.** API-DT-BR02-01…36, X1, X2 *(pass)* | UC-01-ALT1, UC-01-ALT2 *(pass)* | DEF-18 from T1's focus-order data | — | — | PR-02 | DEF-18 | covered-with-known-defect (every traced test passes; the open defect is a keyboard barrier on the due-date control) |
| **BR-03** tare decision | UT-BR03-01…23, UT-MK-04 *(pass)*; UT-KD-04 fail → DEF-04 | **API 15/3.** API-DT-BR03-P1…P5, C1–C3, C5–C9 *(pass)*; API-DT-BR03-C4 xfail → DEF-04; API-RR-10 → DEF-34 | UC-05-MAIN, ALT1…3, EXC1, EXC3, EXC4 *(pass)*; UC-05-EXC2 xfail → DEF-15 | — | — | — | PR-03 | DEF-04, -15, -34 | covered-with-known-defect |
| **BR-04** booking state Active → Undone | UT-BR04-01…24, UT-MK-07/09/10 *(pass)*; UT-KD-01 fail → DEF-01 | **API 36/4.** API-ST-01/02/03/05/06/07/08/10/11, API-DUP-03/04, API-XW-05, UNB/UNT cases *(pass)*; API-ST-04, API-XW-03 xfail → DEF-01; API-METH-UNB/UNT-PUT → DEF-26 | UC-02-MAIN, UC-02-EXC1/2, UC-06-EXC2 *(pass)*; UC-02-EXC3 xfail → DEF-01 | — | AC-13, AC-14 *(pass)*; SC-10 fail → DEF-02 | — | PR-04 | DEF-01, -02, -08 | covered-with-known-defect |

## 2. Requirements coverage

| Measure | Definition | Result |
|---|---|---|
| **M1.1 Requirements coverage** ([gqm.md](gqm.md), EC-7) | FR/BR with ≥ 1 *passing* test ÷ 15 | **15 / 15 = 100 %** (EC-7 target 15/15 met) |
| **Executed coverage** (complement of M1.2b) | FR/BR with ≥ 1 *executed* test ÷ 15 | **15 / 15 = 100 %**; M1.2b untested requirements = 0 |
| M1.2 Fully passing requirements | FR/BR whose every executed traced test passes (expected failures count as failed, gqm §3.3) ÷ 15 | **1 / 15 = 6.7 %**, BR-02 only. The other 14 each have at least one expected-fail test |
| Supporting: no open major defect | FR/BR with no open S1/S2 DEF in the log's FR/BR links ÷ 15 | **3 / 15 = 20 %**: FR-02, FR-07, BR-02 |
| Status column | covered-pass / covered-with-known-defect | 0 covered-pass, **15 covered-with-known-defect** |

**After the DEF-01 fix (PR #2, merged 16:08).**
* Unit: 121 default tests pass; the known-defect group has 4 tests (UT-KD-02…05; UT-KD-01 was replaced by UT-BR04-25).
* API: 279 passed + 86 xfailed (the D-A2-08 markers of API-ST-04 and API-XW-03 removed).
* E2E: 36 passed + 5 expected failures (UC-02-EXC3 now passes).

FR-09 and BR-04 lose DEF-01 but keep DEF-02 (SC-10), so the figures above do not change: M1.1 = 15/15 and
M1.2 = 1/15. The matrix cells still show the pre-fix final-run state.

Interpretation: every requirement is exercised and shown to work in its main flow, so M1.1 meets EC-7. M1.2
shows that almost every requirement still carries at least one documented open defect. Twelve of the 15
requirements carry an open S1 or S2. Merging the DEF-01 fix removes DEF-01 from FR-09 and BR-04, but both still
hold the open S1 DEF-02. FR-10 has no unit test by design: the permission check lives in the controllers, which
the API, E2E and security suites cover.

## 3. Reverse view — test suite → requirements

| Suite (tool) | Tests in the final run | Requirements traced | Count of 15 | Not traced |
|---|---|---|---|---|
| Unit white-box (PHPUnit 13.4.8) | 118 passed (default suite) + 5 known-defect tests run separately (4 failed, 1 error, all expected) | FR-01…FR-09, FR-11, BR-01…BR-04 | 14 | FR-10 (controller level) |
| API + generated data (pytest) | 365: 277 passed, 88 xfailed (21 carry no requirement tag: 19 generator unit tests and 1 data-freshness check, all passed, plus API-SEC-08, xfail → DEF-26) | all | 15 | — |
| Use cases E2E (Playwright, Chromium) | 41: 35 passed, 6 expected failures | all (README traceability matrix) | 15 | — |
| Usability / accessibility (Playwright + axe-core + Lighthouse) | 8 tests: 4 passed, 4 expected failures (T3, T4, T5, T7); audits of 5 screens before/after | FR-01, FR-05, FR-06, FR-09 (journal audit), FR-10, FR-11, BR-01 | 7 | FR-02…FR-04, FR-07, FR-08, BR-02…BR-04 |
| Security (Playwright access matrix + controls; ZAP passive; composer/yarn audit) | 29 Playwright tests green with known mismatches as `test.fail()`; AC 19/20 match; SC 4/10 meet | FR-01, FR-05, FR-06, FR-09, FR-10, FR-11, BR-01, BR-04 | 8 | FR-02…FR-04, FR-07, FR-08, BR-02, BR-03 |
| Performance (k6 2.4.0) | 4 runs, all PASS (checks) | FR-11 | 1 | all others (the write path is covered by the recovery test) |
| Recovery (pytest + fault-injecting SQLite trigger) | 5: 3 passed, 2 xfailed (DEF-08) | FR-01, FR-05, FR-09 | 3 | the rest |

Every requirement is reached by at least three independent levels: unit, API and E2E. FR-10 is the exception, with
API, E2E, security and usability instead of unit. BR-02 is the only rule exercised exhaustively without any failure:
13 unit rows, 38 API decision-table rows and 2 E2E flows.

## 4. Change log

| Version | Date | Change | By |
|---|---|---|---|
| 1.0 | 2026-11-29 | Matrix, coverage figures and reverse view built from the stored final-run evidence and the consolidated defect log | Test management |
| 1.1 | 2026-11-29, after CP-3 | k6 values in the FR-11 row corrected to the reported attempt 3. The earlier figures were the contended attempt 2 ([performance.md §2.3](../area3/performance.md)). After-fix counts added to §2 | Coordinator (AI agent for M1 23I-0053) |
