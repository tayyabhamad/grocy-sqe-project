# Area 2 — API & integration testing and automated test-data generation

Owner: Member 2 (24P-3039) · System under test: Grocy 4.7.1 stock API (W1 purchase, W2 consume, undo) ·
Instance `api`, port 18081 · IDs from `docs/sqe/00-test-basis.md` (FR-01..FR-11, BR-01..BR-04, A-01..A-03).

## 1. Approach (pipeline)

```
openapi/stock-workflows.openapi.yaml ──generate.py──▶ generated/test_data.json ──pytest parametrize──▶ tests/api/test_generated_cases.py
   (our verified contract,                (EP classes + 3-point BVA + REQ / CT /           (one case = one request; read back the
    x-sqe-* test-design hints)             AUTH / ROLE / METH cases, deterministic)          shared record before and after)
                                                                                                │
hand-written: decision tables (BR-02, BR-03), state transitions (BR-04), duplicates (A-01),     ▼
cross-workflow (A-02), rule rejections, error hygiene (A-03)  ───────────────────────▶ test-results/*.json ──▶ api_coverage.py
```

1. **Spec first.** We wrote our own contract for the 8 endpoints and verified each statement with a 182-request
   probe before writing tests (`openapi-verification.md`). Upstream discrepancies U-01..U-12 are recorded there.
2. **Generator** (`tests/team/api/generator/generate.py`). It reads the spec and derives, for every path parameter and
   body field: valid classes (enum values, true/false, null, x-sqe-valid examples), invalid classes (wrong JSON type,
   not-in-enum, invalid date strings, pattern violation, below/above range, domain classes such as a non-existing or
   inactive product), and **3-point BVA** (L−step, L, L+step) for every limit: `minimum`, `exclusiveMinimum`,
   `maximum`, `exclusiveMaximum`, the dynamic maximum "≤ current stock" (BR-01), and `formatMaximum` for dates.
   It also produces required-field omission, content-type / malformed JSON, auth none / invalid / valid, one case per
   role, and one undocumented HTTP method per endpoint. The output is deterministic, so a spec change shows up as a
   `git diff` of the JSON. 19 unit tests pin the rules (`tests/unit/test_generator.py`).
3. **Data-driven tests.** `test_generated_cases.py` contains no test values; every parameter comes from the JSON.
   Each case changes **one** input of a valid base request (one invalid value per test).
4. **Read-back after every success and every rejection** (`support/runner.py`). Before and after each request it
   reads the whole `stock_log` and `stock` tables (`GET /objects/…`) plus the target product's `stock_amount`, entries
   and bookings (`GET /stock/products/{id}`, `/entries`). On rejection nothing may change. On success the documented
   effect must hold: stock ± amount, one booking per entry, the stored field equal to the sent value, entries total =
   `stock_amount`, undone = 1 after undo. Every case's request, response and read-back is logged in `case-log.json`.
5. **Isolation.** An autouse fixture restores the golden DB (`grocyctl reset api`) before every test.
6. **Known defects** are `known_defect` + `xfail(strict=True)` with their defect ID (`known_defects.yaml`, rationale in `ci.md`).

## 2. EP / BVA per input

The full tables (every class and boundary of every input, with value, expected status, actual status and result) are
generated from the generator output and the final run: **`ep-bva-tables.md`**. Summary of the partitions:

| Operation | Input | Valid classes | Invalid classes | BVA limits (3 points each) |
|---|---|---|---|---|
| add | `productId` (path) | active product (1 = base, 2) | "abc", "1.5", −99, 999999 (non-existing), 6 (inactive) | min 1 → 0 / 1 / 2 |
| add | `amount` | 2 (base), 2.5, 1e300 | "abc", true, [1], 1e400, null, −1, omitted | exclusiveMin 0 → −0.01 / 0 / 0.01 |
| add | `best_before_date` | 2030-06-15, 2028-02-29 (leap), null, omitted | 2026-02-30, 2026-13-01, 31/12/2026, "not-a-date", 20261231, 9999-12-31 | formatMax 2999-12-31 → 2999-12-30 / 2999-12-31 / 3000-01-01 |
| add | `purchased_date` | 2026-01-15, null | 5 invalid date classes | — |
| add | `price` | 2.5, null | "abc", true, [1], 1e400, −1 | min 0 → −0.01 / 0 / 0.01 |
| add | `location_id` | 3 (non-freezer), 5 (freezer), null | "abc", 1.5, true, [1], −99, 999 | min 1 → 0 / 1 (non-existing in seed) / 2 |
| add | `shopping_location_id` | null | "abc", −99, 999 (non-existing) | none (no stores in the seed) |
| add | `transaction_type` | purchase, inventory-correction, self-production | 123, "bogus-value", "consume" | — |
| add | `stock_label_type` | 0, 1, 2 | "abc", −100, 102 | min 0 → −1 / 0 / 1, max 2 → 1 / 2 / 3 |
| add | `note` | plain text, null | [1] | — |
| consume | `productId` | 1 (after set-up purchase of 10), 2 | "abc", "1.5", −99, 999999, 6 (inactive), 3 (no stock) | min 1 → 0 / 1 / 2 |
| consume | `amount` | 1 (base) | "abc", true, [1], 1e400, null, −1, stock+5, omitted | exclusiveMin 0 → −0.01 / 0 / 0.01; **dynamic max = stock (10)** → 9.99 / 10 / 10.01 |
| consume | `spoiled`, `exact_amount`, `allow_subproduct_substitution` | true, false | "yes" (spoiled), [1] | — |
| consume | `location_id` | 3 (has stock), null | "abc", 1.5, true, [1], −99, 2 (no stock), 999 | min 1 → 0 / 1 (non-existing) / 2 (no stock) |
| consume | `stock_entry_id` | existing entry (fixture) | "sqe-no-such-entry" | — |
| consume | `transaction_type` | consume, inventory-correction | "bogus-value", "purchase" | — |
| GET product, GET entries | `productId` | 2 | "abc", "1.5", −99, 999999, 6 | min 1 → 0 / 1 / 2 |
| GET booking | `bookingId` | fresh purchase booking, undone booking | "abc", −99, 999999 | min 1 → 0 / 1 / 2 |
| undo booking | `bookingId` | active purchase, active consume | "abc", −99, 999999, already undone | min 1 → 0 / 1 / 2 |
| GET / undo transaction | `transactionId` | purchase tx, consume tx (undo) | "not-a-valid-id" (pattern), "0000000000000" (well-formed, unknown), already undone (undo) | — (fixed format) |
| consume | `recipe_id` | excluded: recipes out of scope (00-test-basis §7) | | |

## 3. Decision tables (API level)

**BR-02 default due date** (`test_decision_tables.py`). The test is exhaustive: 3 location states × 4 freezing-day
values × 3 default-day values = **36 rows** (API-DT-BR02-01..36), plus X1 (an explicit date overrides) and X2 (no
location, but the default location is the freezer). Each row creates a product through the generic API, purchases
1 unit without a due date, and reads the stock entry back. The expected value comes from an oracle written from the
rule text. "today" is the server's date, taken from the same response (`purchased_date`).

| Rule | C1 location given & is freezer | C2 freezing days | C3 default days | Action: due date | Rows |
|---|---|---|---|---|---|
| R1 | yes | −1 | any | 2999-12-31 (never) | 3 |
| R2 | yes | ≥ 0 (0, 30) | any | today + freezing days | 6 |
| R3 | no (none / non-freezer), or yes with freezing < −1 | any (or −2) | −1 | 2999-12-31 | 9 |
| R4 | " | " | > 0 (7) | today + default days | 9 |
| R5 | " | " | 0 | today | 9 |
| X1 | yes | 30 | 7 | explicit best_before_date wins | 1 |
| X2 | no (omitted; default location = Freezer) | −1 | 5 | today + 5 (as specified; risk W-05) | 1 |

**BR-03 tare weight** (SQE Flour Jar: tare 200 g, net stock 1000 g, gross 1200 g):

| Row | Op | Tare | exact_amount | Condition | Expected | Result |
|---|---|---|---|---|---|---|
| P1 | add | yes | — | gross 1199 < tare+stock | 400, no change | pass |
| P2 | add | yes | — | gross 1200 = tare+stock | 400 | pass |
| P3 | add | yes | — | gross 1201 > tare+stock | 200, +1 → 1001 | pass |
| P4 | add | yes | — | gross 1500 | +300 → 1300 | pass |
| P5 | add | no (keyboard) | — | amount 5 | +5 | pass |
| C1 | consume | yes | no | gross 199 < tare | 400 | pass |
| C2 | consume | yes | no | gross 200 = tare | consume all → 0 | pass |
| C3 | consume | yes | no | 200 < gross 1100 < current gross | consume 100 → 900 | pass |
| C4 | consume | yes | no | gross 1300 > current gross | 400 | **xfail D-A2-07** (consumes 100) |
| C5 | consume | yes | no | gross 1200 = current gross | 400 | pass (message misleading: API-RR-10, D-A2-14) |
| C6 | consume | yes | yes | net 100 | → 900 | pass |
| C7 | consume | yes | yes | net 1000 | → 0 | pass |
| C8 | consume | yes | yes | net 1001 > stock | 400 | pass |
| C9 | consume | no (mouse) | yes | 1 | → 4 | pass |

## 4. State-transition table (BR-04)

| ID | From state | Event | Guard | Expected to-state / response | Result |
|---|---|---|---|---|---|
| API-ST-01 | Active (purchase) | undo booking | no later bookings | Undone, 204, stock −10, undone_timestamp set, booking kept | pass |
| API-ST-02 | Undone | undo booking | — | stays Undone, 400 "Booking does not exist or was already undone" | pass |
| API-ST-03 | Active (consume) | undo booking | — | Undone, stock restored 6 → 10 | pass |
| API-ST-04 | Active (purchase) | undo booking | later **consume** on the same entry | stays Active, 400 "subsequent dependent bookings" | **xfail D-A2-08** (204, stock 0) |
| API-ST-05 | Active (purchase) | undo booking | later **correlated** booking (stock edit) | stays Active, 400 "Booking has subsequent dependent bookings, undo not possible" | pass |
| API-ST-06 | Active (transaction) → Undone | undo transaction twice | — | 204, then 400 "This transaction was not found or already undone" | pass |
| API-ST-07 | Undone (via transaction) | undo booking | — | 400 | pass |
| API-ST-08 | Partially undone transaction | undo transaction | one booking already Undone | remaining booking → Undone, stock 10 | pass |
| API-ST-10 | Active | undo by clerk | no STOCK_EDIT | stays Active, 403 "Permission missing: STOCK_EDIT" | pass |
| API-ST-11 | (none) | undo booking 999999 | — | 400 | pass |
| generated | Active / Undone | GET booking | — | 200 in both states | pass |

## 5. Repeated requests, cross-workflow, rule rejections, error hygiene

| ID | What | Expected | Result |
|---|---|---|---|
| API-DUP-01 | identical purchase sent twice | 1 booking, stock 10 (A-01) | **xfail D-A2-09**: 2 bookings, stock 20 |
| API-DUP-02 | identical consume sent twice | stock 4 | **xfail D-A2-09**: stock 3 |
| API-DUP-03/04 | undo booking / transaction twice | 204 then 400, reverted once | pass |
| API-DUP-05 | rejected consume twice | 400, 400, nothing created | pass |
| API-DUP-06 | repeated GETs | identical, no change | pass |
| API-XW-01 | worked example: 0 → purchase 10 → consume 4 → consume 7 rejected → 6 | read-back after each step | pass |
| API-XW-02 | W2 consumes W1's stock first-due-first-out | 2029 entry first | pass |
| API-XW-03 | W1 undo after W2 consume (A-02) | 400, journal consistent | **xfail D-A2-08** |
| API-XW-04/05 | undo consume then consume again; undo in reverse order | consistent journal | pass |
| API-XW-06 | clerk purchases, manager consumes, clerk consume 403 | user_id per booking | pass |
| API-XW-07/08 | location-restricted consume; specific stock entry | | pass |
| API-RR-01..06, 11, 12 | rule rejections with exact messages and no change | | pass |
| API-RR-07 | location 999 + due date | 400 | **xfail D-A2-05** |
| API-RR-08 / 10 | unknown stock entry / tare zero consume: meaningful message | | **xfail D-A2-14** |
| API-RR-09 | label per unit with 2.5 | 400 or 2.5 | **xfail D-A2-12** |
| API-RR-13 | consume 7 from a 5-unit entry (CR-01) | 400 or 7 | **xfail D-A2-16** |
| API-SEC-01, 05, 07, 09 | clean handled 400; key in query; invalid key cannot write; HTML sanitised | | pass |
| API-SEC-02/03/04/10 | no internals in 400 content-type / 403 / 500 / SQL errors | | **xfail D-A2-02** |
| API-SEC-06 / 08 | 401 JSON body / unknown route 404 | | **xfail D-A2-15 / D-A2-11** |

## 6. Results (final run, 2026-11-29)

Command: `tests/team/api/.venv/Scripts/python tests/team/api/tools/run_area2.py --evidence docs/sqe/evidence/area2/run-final --coverage-doc docs/sqe/area2/api-coverage.md`.
Raw output: `docs/sqe/evidence/area2/run-final/` (`console.log`, `junit.xml`, `report.html`, `test-results/{api-calls,case-results,case-log}.json`).

**365 tests: 277 passed, 88 xfailed (known defects), 0 failed, 0 xpassed. Runtime 299 s.**

| Group (file) | Tests | Passed | xfail (known defect) |
|---|---|---|---|
| Generated EP / BVA / REQ / CT / AUTH / ROLE / METH + data-freshness check (`test_generated_cases.py`) | 247 | 175 | 72 |
| Decision tables BR-02 (38) + BR-03 (14) (`test_decision_tables.py`) | 52 | 51 | 1 (D-A2-07) |
| State transitions BR-04 (`test_state_transitions.py`) | 10 | 9 | 1 (D-A2-08) |
| Duplicates A-01 + cross-workflow A-02 (`test_duplicates_and_crossflow.py`) | 14 | 11 | 3 (D-A2-09 ×2, D-A2-08) |
| Rule rejections + error hygiene A-03 (`test_rules_and_security.py`) | 23 | 12 | 11 |
| Generator unit tests (`tests/unit/test_generator.py`) | 19 | 19 | 0 |

Generated cases by technique: EP 141 (85 pass, 56 xfail), BVA 45 (39 pass, 6 xfail), REQ 2 (2 pass), CT 10 (8 pass,
2 xfail), AUTH 24 (24 pass), ROLE 16 (16 pass), METH 8 (8 xfail).

xfails per defect: D-A2-01 13 · D-A2-02 4 · D-A2-03 32 · D-A2-04 9 · D-A2-05 2 · D-A2-06 3 · D-A2-07 1 · D-A2-08 2 ·
D-A2-09 2 · D-A2-10 2 · D-A2-11 9 · D-A2-12 1 · D-A2-13 4 · D-A2-14 2 · D-A2-15 1 · D-A2-16 1 (= 88).

Coverage (from recorded traffic, `api-coverage.md`): endpoints 8/8, methods 8/8, undocumented-method probe 8/8,
documented status codes **26/28 (92.9 %)**, inputs with a valid and an invalid class 24/24, BVA points 45/45,
required-field omission 2/2, content-type / malformed variants 10/10, authentication variants 24/24, role × operation
16/16. The two status codes not observed are honest gaps: **403 on add** (no seeded role lacks STOCK_PURCHASE: the
clerk has it by design) and **400 on GET entries** (the app never returns it, which is defect D-A2-13).

The actual request, response and read-back of every generated case are in `case-log.json`. Hand-written known-defect
tests run with `--runxfail` (showing the actual values) are in `docs/sqe/evidence/area2/defect-details/runxfail-handwritten.txt`.
