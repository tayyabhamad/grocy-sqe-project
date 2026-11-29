# Viva guide — Area 2: API & integration testing + automated test-data generation (Member 2, 24P-3039)

## 0. 30-second summary
"I wrote our own OpenAPI 3.1 contract for the 8 stock endpoints of W1 / W2 / undo and checked every statement with
182 probe requests. A Python generator reads that spec and produces the equivalence classes and 3-point boundary
values for every input, plus protocol cases, into one JSON file. Pytest parametrises over that JSON, so no test value is
hard-coded. Every test starts from a golden database and reads the shared record back before and after each request.
Hand-written tests cover the BR-02 and BR-03 decision tables, BR-04 state transitions, duplicate requests and
cross-workflow integration. A coverage script measures nine API coverage criteria from the recorded traffic. I found
16 defects (D-A2-01..16). They stay visible as strict xfails, which keeps CI green."

## Key numbers (final run 2026-11-29, `docs/sqe/evidence/area2/run-final/`)
* 182 probe requests verified the spec before testing (`probe/probe-results.json`).
* 246 generated cases (EP 141, BVA 45, REQ 2, CT 10, AUTH 24, ROLE 16, METH 8). 365 tests in total:
  **277 passed, 88 xfailed (16 defects), 0 failed**, in 299 s.
* Coverage: endpoints / methods / inputs / BVA / required / content type / auth / roles all 100 %. Documented status
  codes 26/28 (403 on add can't occur because the clerk may purchase; 400 on entries is never returned, which is D-A2-13).
* BR-02: 36 exhaustive + 2 extra rows, all pass. BR-03: 14 rows, 1 defect (C4). BR-04: 10 transitions, 1 defect (ST-04).

## 1. Files (what each one does)

| File | Purpose |
|---|---|
| `tests/team/api/openapi/stock-workflows.openapi.yaml` | Our contract: types, `exclusiveMinimum`/`minimum`/`maximum`, enums, date formats with `formatMaximum`, required fields, API-key security, documented statuses and error schema. `x-sqe-*` extensions give the generator domain knowledge (base request, set-up, roles, existing/non-existing ids). `x-sqe-observed` notes where the app deviates |
| `tests/team/api/openapi/demo/stock-workflows.changed.openapi.yaml` | Copy with two changed constraints, used in the regeneration demo |
| `tests/team/api/generator/generate.py` | The generator: spec → `generated/test_data.json` (deterministic). `--check` verifies the file is current |
| `tests/team/api/generated/test_data.json` | 246 cases: EP 141, BVA 45, REQ 2, CT 10, AUTH 24, ROLE 16, METH 8 |
| `tests/team/api/support/client.py` | HTTP client. Base URL and instance come from env vars. Records every call for coverage. Golden-DB reset. `snapshot()` = read-back of the shared record |
| `tests/team/api/support/runner.py` | Executes one generated case: set-up, placeholders (`$fixture`, `$dynamic`, `$date`, `$raw`), read-back before and after, soft assertions on status, error schema, response schema and effect |
| `tests/team/api/support/data.py` | Loads the spec / data / defect register; validates responses with the spec's JSON Schemas |
| `tests/team/api/known_defects.yaml` | Defect register: case-id patterns → defect id (→ xfail strict) |
| `tests/team/api/tests/api/test_generated_cases.py` | The data-driven tests (EP / BVA / REQ, and CT / AUTH / ROLE / METH) |
| `tests/team/api/tests/api/test_decision_tables.py` | BR-02 (36 + 2 rows), BR-03 (14 rows) |
| `tests/team/api/tests/api/test_state_transitions.py` | BR-04 (ST-01..11) |
| `tests/team/api/tests/api/test_duplicates_and_crossflow.py` | A-01 duplicates (DUP-01..06), W1↔W2 (XW-01..08) |
| `tests/team/api/tests/api/test_rules_and_security.py` | rule rejections with exact messages (RR-*), error hygiene A-03 (SEC-*) |
| `tests/team/api/tests/unit/test_generator.py` | 19 unit tests of the generator (BVA points, classes, determinism, up-to-date file, register sanity) |
| `tests/team/api/tools/probe.py` | Exploratory verification of the spec (evidence `probe/probe-results.json`) |
| `tests/team/api/tools/run_area2.py` | **One command**: generate → pytest (JUnit, HTML, log) → coverage → evidence folder |
| `tests/team/api/tools/regen_demo.py` | **Regeneration loop**: changed spec → regenerate → diff → rerun → list of red tests and why |
| `tests/team/api/tools/api_coverage.py`, `design_tables.py` | Coverage table and EP/BVA tables computed from a real run |
| `docs/sqe/area2/*.md`, `docs/sqe/defects/found-area2.md` | Reports: testing, coverage, weaknesses, verification, regeneration demo, CI |

## 2. Commands (from the repository root)

```bash
python -I tests/team/scripts/grocyctl.py up api 18081                      # start/reset the instance (port 18081)
tests/team/api/.venv/Scripts/python -m pip install -r tests/team/api/requirements.txt   # once (Linux: .venv/bin/python)

tests/team/api/.venv/Scripts/python tests/team/api/generator/generate.py              # regenerate data from the spec
tests/team/api/.venv/Scripts/python -m pytest tests/team/api -q                       # whole suite (~4 min)
tests/team/api/.venv/Scripts/python -m pytest tests/team/api/tests/unit -q            # generator unit tests only (1 s, no server)
tests/team/api/.venv/Scripts/python -m pytest tests/team/api -q -m state_transition   # one group (markers in pytest.ini)
tests/team/api/.venv/Scripts/python -m pytest tests/team/api -q -k "ADD-AMT"          # all generated cases for add.amount
tests/team/api/.venv/Scripts/python -m pytest tests/team/api -q -m known_defect --runxfail   # show the defects as real failures

tests/team/api/.venv/Scripts/python tests/team/api/tools/run_area2.py --evidence docs/sqe/evidence/area2/run-final --coverage-doc docs/sqe/area2/api-coverage.md
tests/team/api/.venv/Scripts/python tests/team/api/tools/regen_demo.py --spec <changed-spec.yaml> --out docs/sqe/evidence/area2/regeneration/live
```

## 3. How to explain the assertions (what one test checks)

Take `API-BVA-CON-AMT-DMAX-ABOVE` (consume 10.01 when the stock is 10):
1. Reset to the golden DB, then the set-up from the spec (`x-sqe-setup`) purchases 10 SQE Keyboard.
2. The value `{$dynamic: stock_amount, offset: 0.01}` is resolved at run time: GET product → 10 → 10.01.
3. **Read-back before**: all `stock_log` and `stock` rows, and the keyboard's stock_amount, entries and bookings.
4. Send `POST /stock/products/1/consume {"amount": 10.01}`.
5. **Read-back after**, then check: status = 400 (expected status from the generator: invalid → 400),
   the body has a non-empty `error_message` (error schema), and **nothing changed** in either table.
For a valid case (e.g. `…-DMAX-AT`, amount 10): status 200, response valid against the `StockLogEntry` schema, the
bookings' amounts sum to −10, stock 10 → 0, booking count + 1, entries total = stock_amount.
All problems are collected before the test fails, so a defect report shows both the wrong status and what it did to
the data ("status 200 != expected 400; rejected request changed state: bookings 2->3, stock_amount 0.0->2.0").

Why 3-point BVA: for `amount > 0` the points are −0.01 (invalid), 0 (invalid: an exclusive limit is itself invalid)
and 0.01 (valid). For "≤ stock" they are 9.99 / 10 valid and 10.01 invalid. The step is the spec's `x-sqe-step`
(0.01, because Grocy allows decimal amounts).

## 4. The live task: "here is an updated spec / changed rule — predict, change, show"

1. **Predict** from the rules (section 3 and the generator docstring). Example: `maximum: 1000` on add `amount`
   → new cases MAX-BELOW 999.99 (valid), MAX-AT 1000 (valid), MAX-ABOVE 1000.01 (invalid), EP above-range 1001
   (invalid). The existing valid example 1e300 flips to invalid (the generator re-classifies examples that break a
   limit). The app enforces no maximum, so the three invalid cases will FAIL (200 instead of 400) and the two
   valid ones pass. Changing a limit's kind (`minimum` → `exclusiveMinimum`) renames the BVA cases (MIN → XMIN) and
   flips the "at" point from valid to invalid.
2. **Change**: copy the spec and edit it, e.g. `cp tests/team/api/openapi/stock-workflows.openapi.yaml /tmp/new.yaml`, or use the examiner's file.
3. **Show**: `tests/team/api/.venv/Scripts/python tests/team/api/tools/regen_demo.py --spec /tmp/new.yaml --out docs/sqe/evidence/area2/regeneration/live`.
   It prints the case-level diff (added / removed / changed) and runs only the generated tests against the new data
   (~2.5 min), then writes `summary.md` with every red test and its reason. Open `diff.md` and `summary.md`.
4. **Explain** each red test: is it a new rule the app does not implement (a real failure → a new defect, or
   change the app)? Or a renamed case that hits an already known defect (then extend the pattern in
   `known_defects.yaml`)? The committed baseline files are never touched by the demo.
5. If they change a **business rule** rather than the spec (e.g. "BR-02: freezing −1 now means +365 days"): edit the
   oracle `br02_oracle()` in `test_decision_tables.py`, then run `-m decision_table`. The rows whose rule changed
   (R1: 3 rows) fail, because the app still writes 2999-12-31.

The recorded demo (amount maximum 1000 + price exclusiveMinimum 0) is in `docs/sqe/area2/regeneration-demo.md`.

## 5. Likely examiner questions (short answers)

1. **Why write your own spec instead of using upstream's?** Upstream's is huge and partly wrong for our endpoints:
   wrong `stock_label_type` meaning (U-01), wrong default due date (U-02), no required fields or limits, no
   401/403/500. A generator is only as good as its spec, so we needed a verified one (`openapi-verification.md`).
2. **Is your spec "accurate" if the app violates it?** It states the intended contract. Every statement was checked
   against the app. Where the app deviates, the spec says so (`x-sqe-observed`) and the deviation is a defect, so the
   spec is accurate about both the intent and the actual behaviour.
3. **How are equivalence classes derived?** From the schema: type, enum, boolean, nullable, format/pattern and
   ranges. Domain classes come from `x-sqe-valid` / `x-sqe-invalid` (non-existing / inactive product, location
   without stock). The "omitted" classes of optional fields are covered together in the BASE case. Invalid classes are
   tested one per test.
4. **Why is BVA at an exclusive limit invalid?** `exclusiveMinimum: 0` means the value must be > 0, so 0 itself is
   outside. At an inclusive `minimum: 0` (price), 0 is valid.
5. **What is the dynamic boundary?** BR-01 "consume ≤ current stock". The limit is not a constant, so the
   generator emits `{$dynamic: stock_amount, offset}` and the runner resolves it from a read-back at run time.
6. **How do you prove nothing changed after a rejection?** Before and after every request we read the complete
   `stock_log` and `stock` tables plus the product's stock_amount, entries and bookings, and compare them.
7. **Why xfail instead of letting the tests fail?** The build should be red only for new problems. `strict=True`
   turns a fixed defect into a red XPASS, so the register can't go stale. xfail tests still execute and still produce
   evidence. Skip would hide them.
8. **How do you measure "all API coverage criteria"?** `api_coverage.py` uses the recorded traffic (only calls made by
   tests) and the test outcomes. It reports endpoints, methods, documented status codes per operation, inputs with a
   valid and an invalid class, BVA points, required omission, content type / malformed JSON, auth none / invalid /
   valid, and roles. See `api-coverage.md` for the numbers.
9. **Most serious defects?** D-A2-08 (undo after consume makes journal and stock disagree, A-02), D-A2-16 (consume
   with `stock_entry_id` reports success but consumes less, CR-01), D-A2-07 (tare `abs()`), D-A2-05 (stock at a
   non-existing location), and D-A2-01/02 (500s with stack traces and absolute paths, A-03).
10. **Duplicates — is a second booking really a defect?** By assumption A-01, yes for *retries of the same request*.
    Grocy has no idempotency key, so a network retry doubles the purchase (we measured stock 20 instead of 10).
    The fix is an `Idempotency-Key` header. The undo endpoints are naturally idempotent (second call → 400; DUP-03/04 pass).
11. **Why 400 for a non-existing product instead of 404?** That is Grocy's convention, and our contract documents the
    actual 400. We report it as design weakness W-01 rather than a failing test.
12. **How is test isolation achieved?** Each test restores the golden SQLite DB (`grocyctl reset api`). The instance
    is separate (port 18081), so other team members' suites cannot interfere.
13. **How do you know "today" for BR-02 in CI (UTC) and locally (UTC+5)?** We take the server's own date from the
    `purchased_date` of the same response, so the time zones of client and server don't matter.
14. **Does the generator have tests?** Yes, 19 unit tests: BVA points for every limit kind, the dynamic and date limits,
    the classes, one changed input per case, determinism, the committed JSON being current, and every register pattern
    matching a test.
15. **What did you not cover?** `recipe_id` (recipes out of scope); `shopping_location_id` has no BVA (no stores in the
    seed); partial-write recovery (CR-04, no DB transaction) belongs to Area 3; concurrency (two parallel consumes) was not tested.
16. **What is the difference between a booking and a transaction?** A booking is one `stock_log` row (one per stock
    entry touched). A transaction groups all bookings of one request (same `transaction_id`). Undo exists for both.
