# Our OpenAPI contract: how each statement was verified, and where upstream's spec is wrong

Spec: `tests/team/api/openapi/stock-workflows.openapi.yaml` (OpenAPI 3.1, 8 operations, API-key security).
Method: before writing any test, `tests/team/api/tools/probe.py` sent 182 single requests to the `api` instance
(golden-DB reset before each one; read-back of stock amount, bookings and entries after each one). The raw output is in
`docs/sqe/evidence/area2/probe/probe-results.json`. Every statement below was then re-checked by the test suite
(`docs/sqe/evidence/area2/run-final/`). "Probe" names refer to the `probe` field of that JSON file.

## 1. Statements of our contract and their verification

| # | Statement in our spec | Verified by (probe / test) | Result |
|---|---|---|---|
| V-01 | All 8 operations need `GROCY-API-KEY`; missing or unknown key → 401 | probes "auth none/invalid …"; 24 AUTH cases | holds (401). The body is empty text/html → D-A2-15 |
| V-02 | add: `amount` required → 400 "An amount is required" | "add amount missing", "add empty object"; API-REQ-ADD-AMT-OMITTED | holds |
| V-03 | add/consume: `amount` `exclusiveMinimum: 0` → 0 / −0.01 rejected, 0.01 accepted | "add amount=0/-1/0.01"; API-BVA-*-AMT-XMIN-* | holds ("Amount can't be <= 0") |
| V-04 | add: no upper limit on `amount` (1e300 accepted) | "add amount=1e+300"; API-EP-ADD-AMT-V-VERY-LARGE-AMOUNT | holds (documented as weakness W-03) |
| V-05 | add/consume: `amount` is a JSON number; other types → 400 | "add amount='abc'/None/[1]/True", raw 1e400 | **deviates**: 500 (D-A2-01) or accepted (`true` → 1, D-A2-03) |
| V-06 | consume: `amount` ≤ current stock (dynamic maximum, BR-01) | "consume amount=5/4.99/5.01/6"; API-BVA-CON-AMT-DMAX-* | holds (5 ok, 5.01 → 400) |
| V-07 | `productId` must exist and be active → else 400 "Product does not exist or is inactive" | "add/consume productId=0/-1/999999/6"; EP PID classes | holds for add, consume, GET product. **Deviates** for GET entries (200 [] → D-A2-13) |
| V-08 | `productId` is an integer | "add productId='abc'/'1.5'" | **deviates**: "abc" → 500 (D-A2-01), "1.5" → product 1 (D-A2-03) |
| V-09 | `best_before_date` format date, ≤ 2999-12-31; omitted → BR-02 default | "add best_before_date=…" (10 probes); BR-02 decision table | default holds. **Deviates**: invalid dates silently replaced by the default (D-A2-03), 3000-01-01 accepted (D-A2-04) |
| V-10 | `purchased_date` format date; omitted → server's today | "add purchased_date=…" | default holds; invalid silently replaced by today (D-A2-03) |
| V-11 | `price` number ≥ 0 or null | "add price=…" (7 probes) | **deviates**: −1 stored (D-A2-04), "abc" dropped (D-A2-03) |
| V-12 | `location_id` must exist | "add location_id=999/0/-1" with and without date | holds **only without** `best_before_date` → D-A2-05 |
| V-13 | `shopping_location_id` must exist | "add shopping_location_id=999" | **deviates**: stored (D-A2-05) |
| V-14 | add `transaction_type` ∈ {purchase, inventory-correction, self-production} | "add transaction_type=…" | holds ("consume"/"bogus" → 400 "Transaction type … is not valid") |
| V-15 | `stock_label_type` 0 = none, 1 = single, 2 = one entry per unit | "add stock_label_type=0..3,-1 amount=2.5" | 0/1/2 semantics hold (2 → one entry per unit). **Deviates**: −1/3 accepted (D-A2-04), 2 with 2.5 → 2 units (D-A2-12) |
| V-16 | `note` HTML is sanitised | "add note html"; API-SEC-09 | holds (`<script>` removed) |
| V-17 | body must be `application/json`; malformed JSON → 400 | "add text/plain / no content-type / malformed json"; CT cases | holds. **Deviates** for `application/json; charset=utf-8` (D-A2-10) |
| V-18 | consume `spoiled` boolean, stored as 0/1 | "consume spoiled=…" | holds for true/false. "yes" → 1 (D-A2-03), [1] → 500 (D-A2-01) |
| V-19 | consume `location_id` restricts the stock considered | "consume location_id=3/2/999"; API-XW-07 | holds. 0/"abc" silently ignored (D-A2-03) |
| V-20 | consume `stock_entry_id` consumes from that entry | API-XW-08 | holds for amount ≤ entry. **Deviates** for amount > entry (D-A2-16, CR-01). Unknown id → misleading message (D-A2-14) |
| V-21 | consume `transaction_type` ∈ {consume, inventory-correction} | "consume transaction_type=…"; CON-TTYPE cases | **deviates**: field ignored (D-A2-06, CR-02) |
| V-22 | consume returns one booking per stock entry touched, FIFO by due date | API-XW-02, API-ST-08 | holds |
| V-23 | undo booking → 204 empty; Active → Undone; undone booking → 400 | "undo purchase booking (twice)"; API-ST-01/02 | holds |
| V-24 | undo blocked by later dependent bookings | API-ST-05 (correlated edit) passes; API-ST-04 (consume) | holds only for **correlated** bookings → D-A2-08 |
| V-25 | GET booking returns the row, active or undone; unknown → 400 "Stock booking does not exist" | "GET booking …", "GET undone booking" | holds ("abc" also → 400) |
| V-26 | transactions: GET → array of bookings; undo → 204; unknown/undone → 400 | "GET/undo transaction …"; API-ST-06/07 | holds |
| V-27 | clerk (STOCK_PURCHASE only): add 200; consume / undo booking / undo transaction 403 | "clerk …"; 16 ROLE cases; API-ST-10, API-XW-06 | holds. The 403 body leaks a stack trace (D-A2-02) |
| V-28 | error body is `{"error_message": string}` with nothing else (A-03) | API-SEC-01..04, 10 | holds for handled 400s. **Deviates** for 400 Bad Content-Type, 403, 500 and SQL errors (D-A2-02) |
| V-29 | undocumented methods → 405 | 8 METH cases | **deviates**: 200 empty (D-A2-11) |
| V-30 | BR-02 / BR-03 rules as in 00-test-basis | 38 + 14 decision-table rows | BR-02 holds in all 38 rows. BR-03 deviates in row C4 (D-A2-07) |

## 2. Discrepancies in upstream's `grocy.openapi.json` (for the same 8 endpoints)

| # | Upstream says | Reality (verified) | Our spec |
|---|---|---|---|
| U-01 | `stock_label_type`: "`1` = No label, `2` = Single label, `3` = Label per unit" | 0 = none, 1 = single, **2 = per unit** (probe: 2 → two entries of 1; 3 behaves like 0) | `minimum 0, maximum 2` with correct meaning |
| U-02 | `best_before_date`: "when omitted, the current date is used" | the default comes from the product (BR-02), e.g. 2999-12-31 for SQE Keyboard, +7 days for Milk, +30 days in the freezer | documented as BR-02 default |
| U-03 | request bodies have no `required` list | `amount` is required ("An amount is required") | `required: [amount]` |
| U-04 | `amount` has no minimum | `> 0` is enforced | `exclusiveMinimum: 0` |
| U-05 | `transaction_type` → `StockTransactionType` enum {purchase, consume, inventory-correction, product-opened} | add accepts purchase / inventory-correction / **self-production** (not in enum) and rejects consume / product-opened; consume ignores the field completely | separate enums per operation |
| U-06 | only 200 and 400 documented (entries: also 500) | 401 (no/invalid key), 403 (missing permission) and 500 (type errors) occur on every write operation | 401 / 403 / 500 documented |
| U-07 | `Error400` = `{error_message}` | some 400s and every 403/500 add `error_details {stack_trace, file, line}` | documented as observed and marked as contract violation (A-03) |
| U-08 | entries: 400 for a non-existing product | 200 `[]` | contract 400, deviation recorded (D-A2-13) |
| U-09 | consume `stock_entry_id`: "if used, the amount has to be 1" | not enforced; any amount ≤ product total is accepted (and may be partly ignored, D-A2-16) | constraint described as observed |
| U-10 | no security on error / auth responses described; the API key may also be sent as a query parameter (not in the spec) | `?GROCY-API-KEY=` works (API-SEC-05) | documented in `securitySchemes` description, weakness W-04 |
| U-11 | `price` has no minimum, dates no maximum | (none enforced) | `minimum: 0`, `formatMaximum: 2999-12-31` as intended contract |
| U-12 | `GET /stock/transactions/{id}` — no format for the id | ids are PHP `uniqid()` = 13 lowercase hex characters | `pattern: ^[0-9a-f]{13}$` |
