# Defects found by Area 2 (API & integration testing) — D-A2-01 … D-A2-16

Owner: Member 2 (24P-3039). System: Grocy 4.7.1, instance `api` on port 18081 (`grocyctl.py up api 18081`), golden DB
restored before every test. All "actual" results come from real runs. Raw evidence:

* exploratory probe: `docs/sqe/evidence/area2/probe/probe-results.json` (182 probes, each one after a reset, with read-back)
* final suite run: `docs/sqe/evidence/area2/run-final/` (`junit.xml`, `console.log`, `report.html`, `test-results/case-log.json` = request/response/read-back of every generated case)
* hand-written known-defect tests run with `--runxfail` (actual assertion messages): `docs/sqe/evidence/area2/defect-details/runxfail-handwritten.txt`

Every defect has at least one test marked `@pytest.mark.known_defect("D-A2-nn")` + `xfail(strict=True)` (register:
`tests/team/api/known_defects.yaml`). The suite stays green while the defect exists and turns red the day it is fixed.

Severity: S1 critical … S4 cosmetic/minor. Priority: P1 fix first … P3 later.

| ID | Title | Sev | Prio | Category | Linked | Tests |
|---|---|---|---|---|---|---|
| D-A2-01 | Wrong JSON type / non-numeric path id → unhandled TypeError → HTTP 500 | S2 | P1 | Input validation / error handling | FR-03, FR-06, BR-01 | 13 generated cases |
| D-A2-02 | Error bodies leak stack trace, absolute paths, call arguments, raw SQL errors | S2 | P1 | Security (information disclosure) | A-03 | API-SEC-02/03/04/10 |
| D-A2-03 | Invalid optional inputs silently coerced or ignored (200, stock changed) | S3 | P2 | Input validation | FR-01, FR-02, FR-05, FR-08 | 32 generated cases |
| D-A2-04 | Range limits not enforced (price < 0, due date > 2999-12-31, label type ∉ 0..2, store id < 1) | S3 | P2 | Input validation | FR-01 | 9 generated cases |
| D-A2-05 | Stock stored at a non-existing location (when a due date is sent) / for a non-existing store | S2 | P1 | Data integrity | FR-01, FR-03 | API-RR-07, API-EP-ADD-SLOC-I-NON-EXISTING-STORE |
| D-A2-06 | Consume ignores `transaction_type` (misspelled key `transactiontype`) — code review CR-02 | S3 | P2 | Functional | FR-05 | 3 generated cases |
| D-A2-07 | Tare consume with gross weight above the current gross still removes stock | S2 | P1 | Functional / data integrity | BR-03, FR-04 | API-DT-BR03-C4 |
| D-A2-08 | **FIXED** — Purchase can be undone after part of it was consumed; journal and stock disagree | S2 | P1 | Data integrity / state | BR-04, FR-09, A-02 | API-ST-04, API-XW-03 |
| D-A2-09 | Identical purchase / consume sent twice creates duplicate bookings | S3 | P2 | Reliability (idempotency) | FR-01, FR-05, A-01 | API-DUP-01, API-DUP-02 |
| D-A2-10 | `Content-Type: application/json; charset=utf-8` rejected with 400 | S3 | P2 | Interoperability | FR-01, FR-05 | API-CT-ADD/CON-JSON-CHARSET |
| D-A2-11 | Undocumented methods and unknown `/api` routes answer 200 with empty body | S3 | P3 | API conformance | — | 8 METH cases, API-SEC-08 |
| D-A2-12 | `stock_label_type=2` with fractional amount drops the fraction (2.5 → 2) | S3 | P2 | Data loss | FR-01 | API-RR-09 |
| D-A2-13 | `GET …/entries` answers 200 [] for unknown / inactive / ≤ 0 product | S4 | P3 | Consistency | FR-11 | 4 generated cases |
| D-A2-14 | Misleading error "No transaction was found by the given transaction id" | S4 | P3 | Error handling | FR-08, BR-03 | API-RR-08, API-RR-10 |
| D-A2-15 | 401 has an empty `text/html` body instead of a JSON error | S4 | P3 | API conformance | FR-10 | API-SEC-06 |
| D-A2-16 | Consume with `stock_entry_id` checks amount against product total; reports success, consumes less — code review CR-01 | S2 | P1 | Functional / data integrity | FR-08, FR-06, BR-01 | API-RR-13 |

---

### D-A2-01 — Wrong JSON type / non-numeric path id raises an unhandled TypeError → HTTP 500
* **Severity / priority:** S2 / P1 · **Category:** input validation, error handling · **Linked:** FR-03, FR-06, BR-01
* **Steps:** `POST /api/stock/products/1/add` with header `GROCY-API-KEY: <manager>` and body `{"amount":"abc"}`. Same for `[1]`, `null`, the literal `1e400`, `POST …/consume`, and `GET /api/stock/products/abc` (also `/entries`, `/add`, `/consume`). Also `{"amount":1,"spoiled":[1]}` on consume.
* **Expected:** 400 with `{"error_message": "..."}` and no state change (spec: `amount` is a `number`, `productId` an `integer`).
* **Actual:** **500**. The body contains `error_message` = PHP TypeError text, e.g. `StockService::AddProduct(): Argument #2 ($amount) must be of type float, string given, called in E:\…\StockApiController.php on line 151`, plus `error_details.stack_trace`. Stock is unchanged.
* **Root cause:** the controller passes the raw body value to typed service parameters (`StockApiController.php` L151 / L318 → `StockService::AddProduct(int $productId, float $amount, …)` L112, `ConsumeProduct(…, bool $spoiled …)` L365). The resulting `TypeError` is an `Error`, not an `Exception`, so `catch (\Exception $ex)` does not catch it and Slim's `ExceptionController` answers 500. The 1e400 value becomes the string `"INF"` after HTML purification.
* **Evidence:** cases `API-EP-*-AMT-I-TYPE-{NON-NUMERIC-STRING,ARRAY,NULL,NUMBER-OVERFLOW-1E400}`, `API-EP-*-PID-I-TYPE-NON-NUMERIC-STRING`, `API-EP-CON-SPOIL-I-TYPE-ARRAY` in `run-final/test-results/case-log.json`; probe entries "add amount='abc'", "GET product 'abc'".
* **Fix:** validate types in the controller (`is_numeric`, `filter_var(..., FILTER_VALIDATE_INT)`), and catch `\Throwable` → 400.

### D-A2-02 — Error responses leak stack trace, absolute server paths, call arguments or raw SQL errors (A-03)
* **Severity / priority:** S2 / P1 · **Category:** security, information disclosure (OWASP A05) · **Linked:** A-03
* **Steps:** (a) `POST …/add` with `Content-Type: text/plain`. (b) clerk key `POST /api/stock/products/2/consume {"amount":1}`. (c) `{"amount":"abc"}`. (d) `{"amount":1,"note":[1]}`.
* **Expected:** an error body with only a generic `error_message`, and no internals.
* **Actual:** (a) 400 and (b) 403 carry `error_details.stack_trace`, `file` and `line` with the absolute path `E:\Fast_University\…\StockApiController.php`. (c) The 500 message itself contains the path and the call arguments. (d) 400 `SQLSTATE[HY000]: General error: 1 table stock_log has no column named note_id` reveals the DB schema.
* **Root cause:** `app.php` L121 `addErrorMiddleware(true, false, false)` hard-codes `displayErrorDetails = true`, and `ExceptionController.php` then adds `error_details`. `GetParsedAndFilteredRequestBody` (content-type check) and `User::CheckPermission` run **outside** the controller's try/catch (`StockApiController.php` L87-89, L259), so they reach the ExceptionController. Raw PDO messages are passed through `GenericErrorResponse`.
* **Evidence:** `defect-details/runxfail-handwritten.txt` (API-SEC-02/03/04/10); probe "clerk consume", "add text/plain".
* **Fix:** `displayErrorDetails = (GROCY_MODE === 'dev')`, and map exceptions to generic messages. Log the details server-side only.

### D-A2-03 — Invalid optional inputs are silently coerced or ignored (HTTP 200, stock changed)
* **Severity / priority:** S3 / P2 · **Category:** input validation · **Linked:** FR-01, FR-02, FR-05, FR-08
* **Steps / actual (each request alone; manager key):**
  * `POST …/1/add {"amount":2,"best_before_date":"2026-02-30"}` (or `2026-13-01`, `31/12/2026`, `not-a-date`, `20261231`) → 200. The entry is stored with the BR-02 **default** date `2999-12-31`.
  * `purchased_date` invalid → 200, stored as today. `price` `"abc"`/`true`/`[1]`/`1e400` → 200 with price `null`.
  * `location_id` `"abc"`/`true`/`[1]` → 200 at the default location. `shopping_location_id "abc"` and `stock_label_type "abc"` → 200.
  * `amount: true` → 200 and 1 unit booked. Path id `1.5` → product 1.
  * Consume `spoiled:"yes"` → spoiled=1. `exact_amount:[1]` / `allow_subproduct_substitution:[1]` → 200. `location_id` `0`/`"abc"`/`true`/`[1]` → filter ignored, consumes from any location.
* **Expected:** 400 and no change. The client asked for a specific date, location or price and gets something else without notice.
* **Root cause:** `StockApiController::AddProduct` L104-148 uses `if (array_key_exists(k) && IsIsoDate/is_numeric(v)) {use v}`, with an implicit `else` that falls back to the default. Consume L294 uses `!empty($requestBody['location_id'])`. Booleans are passed through unchecked, and PHP's coercive typing turns `true` into `1.0` and `"1.5"` into `1`.
* **Evidence:** 32 xfailed generated cases (see `known_defects.yaml` D-A2-03); each case-log entry shows `rejected request changed state: bookings 2->3 … stock_amount 0.0->2.0`.
* **Fix:** when a key is present and invalid, reject with 400 naming the field.

### D-A2-04 — Range limits not enforced
* **Severity / priority:** S3 / P2 · **Category:** input validation · **Linked:** FR-01
* **Steps:** add with `price: -0.01` / `-1`; `best_before_date: "3000-01-01"` / `"9999-12-31"`; `stock_label_type: -1` / `3` / `-100` / `102`; `shopping_location_id: -99`.
* **Expected:** 400 (spec: `price minimum 0`, due date `formatMaximum 2999-12-31` = the "never overdue" sentinel, `stock_label_type 0..2`, ids ≥ 1).
* **Actual:** 200. A negative price is stored and feeds stock value and price history. Out-of-range label types are treated as 0.
* **Root cause:** the controller only checks `is_numeric` and `IsIsoDate`. The service has no range checks.
* **Evidence:** cases `API-BVA-ADD-PRICE-MIN-BELOW`, `API-BVA-ADD-BBD-DMAX-ABOVE`, `API-BVA-ADD-LABEL-M{IN-BELOW,AX-ABOVE}` and others in `case-log.json`.
* **Fix:** add the range checks (and document them in upstream's OpenAPI).

### D-A2-05 — Purchase stores stock at a non-existing location (when a due date is sent) or for a non-existing store
* **Severity / priority:** S2 / P1 · **Category:** data integrity (referential) · **Linked:** FR-01, FR-03
* **Steps:** `POST …/1/add {"amount":1,"location_id":999,"best_before_date":"2030-01-01"}`. Also `{"amount":2,"shopping_location_id":999}`.
* **Expected:** 400 "Location does not exist", as for the same request without a date.
* **Actual:** 200, and the stock entry is read back with `location_id 999` (probe "add location_id=999 + date": entries `[[1, '2030-01-01', 999]]`). The store 999 is stored as well. The orphan stock does not appear under any location in the UI.
* **Root cause:** `StockService::AddProduct` L146-155 checks `LocationExists` only inside `if ($bestBeforeDate == null)`. `shopping_location_id` is never checked.
* **Evidence:** API-RR-07 (`runxfail-handwritten.txt`: `state changed: 0.0 -> 1.0`), `API-EP-ADD-SLOC-I-NON-EXISTING-STORE`.
* **Fix:** move the location check before the due-date block, and add a shopping-location check.

### D-A2-06 — Consume ignores `transaction_type` (code review CR-02, confirmed)
* **Severity / priority:** S3 / P2 · **Category:** functional · **Linked:** FR-05
* **Steps:** with keyboard stock 10, send `POST …/1/consume {"amount":1,"transaction_type":"inventory-correction"}`. Repeat with `"bogus-value"` and `"purchase"`.
* **Expected:** an `inventory-correction` booking. 400 for `bogus-value` and `purchase` (not valid for consume).
* **Actual:** all three answer 200 with `transaction_type: "consume"`.
* **Root cause:** `StockApiController.php` L282-284 checks `array_key_exists('transaction_type', …) && !empty($requestBody['transactiontype'])`. The second key is misspelled, so the condition is always false.
* **Evidence:** `API-EP-CON-TTYPE-V-ENUM-INVENTORY-CORRECTION` (problem: `booking.transaction_type = 'consume', sent 'inventory-correction'`), `…-I-NOT-IN-ENUM`, `…-I-PURCHASE-TYPE-NOT-ALLOWED-FOR-CONSUME`.
* **Fix:** read `transaction_type` and validate it against `consume|inventory-correction`.

### D-A2-07 — Tare-weight consume with a gross weight above the current gross still removes stock
* **Severity / priority:** S2 / P1 · **Category:** functional / data integrity · **Linked:** BR-03, FR-04
* **Steps:** SQE Flour Jar (tare 200 g, net stock 1000 g, so current gross 1200 g). Send `POST /api/stock/products/5/consume {"amount":1300}`.
* **Expected:** 400. A container that weighs more than before means nothing was consumed (BR-03).
* **Actual:** 200 and 100 g are consumed (booking amount −100, stock 900).
* **Root cause:** `StockService::ConsumeProduct` L398 `$amount = abs($amount - stock - tare)`. The `abs()` turns a gross *increase* into a consumption.
* **Evidence:** API-DT-BR03-C4 (`runxfail-handwritten.txt`), probe "BR-03 consume flour gross=1300" (stock 1000 → 900).
* **Fix:** reject when `$amount > stock + tare`, and drop the `abs()`.

### D-A2-08 — Purchase booking can be undone after part of it was consumed (A-02)

**Status: fixed** by Member 1's fix pull request (`StockService::UndoBooking`, same root cause as D-A1-01). API-ST-04 and API-XW-03 were `xfail(strict=True)` until the fix. After it they XPASSed (evidence: the strict-xfail failure), and the register entry was removed so they now run as normal passing tests.
* **Severity / priority:** S2 / P1 · **Category:** data integrity, state transition · **Linked:** BR-04, FR-09, A-02
* **Steps:** purchase 10 SQE Keyboard, then consume 4, then `POST /api/stock/bookings/{purchaseBookingId}/undo`.
* **Expected:** 400 "Booking has subsequent dependent bookings, undo not possible". Stock stays 6.
* **Actual:** 204. Stock becomes **0** (the 6 remaining units are deleted) while the consume booking (−4) stays active, so the active bookings sum to −4 against a stock of 0. Undoing the consume afterwards creates 4 units out of nothing.
* **Root cause:** `StockService::UndoBooking` L1497. The dependency query uses `(correlation_id IS NOT NULL OR correlation_id != :3)`, and with a NULL `correlation_id` this only matches later bookings that **have** a correlation id (stock edits/transfers). Plain consume bookings are not counted. L1513-1514 then deletes every stock row with that `stock_id`. The guard itself works for correlated bookings (API-ST-05 passes).
* **Evidence:** API-ST-04 (`undo allowed (204); stock now 0.0`), API-XW-03 (`stock_amount=0.0 but active bookings sum to -4.0`).
* **Fix:** block the undo if any later active booking exists for the same `stock_id`.

### D-A2-09 — Repeating an identical request creates duplicate bookings (A-01)
* **Severity / priority:** S3 / P2 · **Category:** reliability (idempotency) · **Linked:** FR-01, FR-05, A-01
* **Steps:** send `POST …/1/add {"amount":10,"best_before_date":"2030-01-01","price":2.5,"location_id":3}` twice, as a client retry would after a timeout. Separately, send `POST …/2/consume {"amount":1}` twice.
* **Expected (A-01):** a retried identical request is not booked twice.
* **Actual:** both purchases answer 200: 2 bookings, stock 20. Both consumes answer 200: 3 bookings, stock 3 (5 − 2).
* **Root cause:** no idempotency key or duplicate detection. Every call gets a new `uniqid()` transaction id (`AddProduct` L186).
* **Evidence:** API-DUP-01/02 in `runxfail-handwritten.txt`; probe "duplicate purchase twice".
* **Fix:** support an `Idempotency-Key` header (store key → transaction id), or let clients send `transaction_id`.

### D-A2-10 — `Content-Type: application/json; charset=utf-8` rejected
* **Severity / priority:** S3 / P2 · **Category:** interoperability · **Linked:** FR-01, FR-05
* **Steps:** `POST …/1/add {"amount":2}` with header `Content-Type: application/json; charset=utf-8`.
* **Expected:** 200. The charset parameter is valid for the media type (RFC 8259 / RFC 9110), and many HTTP clients send it by default.
* **Actual:** 400 "Bad Content-Type", including a stack trace (D-A2-02).
* **Root cause:** `BaseApiController::GetParsedAndFilteredRequestBody` L161 compares the header string exactly: `getHeaderLine('Content-Type') != 'application/json'`.
* **Evidence:** `API-CT-ADD-JSON-CHARSET`, `API-CT-CON-JSON-CHARSET`.
* **Fix:** compare only the media type (`explode(';', …)[0]`, trimmed, case-insensitive).

### D-A2-11 — Undocumented methods and unknown `/api` routes answer 200 with an empty body
* **Severity / priority:** S3 / P3 · **Category:** API conformance · **Linked:** —
* **Steps:** `PUT /api/stock/products/1/add`, `PUT /api/stock/bookings/1`, … (one per endpoint). Also `GET /api/stock/no-such-endpoint`.
* **Expected:** 405 Method Not Allowed / 404 Not Found.
* **Actual:** 200 with an empty body. A client cannot tell a typo from success. Nothing changes (state checked).
* **Root cause:** `routes.php` L274 `$app->any('/api/{routes:.+}', …)` is a catch-all meant for CORS pre-flight, and it answers every method and path.
* **Evidence:** 8 `API-METH-*-PUT` cases; API-SEC-08 (`200 ''`).
* **Fix:** limit the catch-all to `OPTIONS`.

### D-A2-12 — `stock_label_type=2` with a fractional amount silently drops the fraction
* **Severity / priority:** S3 / P2 · **Category:** data loss · **Linked:** FR-01
* **Steps:** `POST …/1/add {"amount":2.5,"stock_label_type":2}`.
* **Expected:** 400 (a label per unit needs whole units), or 2.5 units stored.
* **Actual:** 200, two entries of 1. Stock is 2, not 2.5, and the response does not say so.
* **Root cause:** `StockService::AddProduct` L193 `for ($i = 1; $i <= $amount; $i++)` creates `floor(amount)` entries of 1.
* **Evidence:** API-RR-09 (`200: stock_amount 2.0 for amount 2.5`); probe "add stock_label_type=2 amount=2.5".
* **Fix:** reject non-integer amounts when `stock_label_type = 2`.

### D-A2-13 — `GET /stock/products/{id}/entries` answers 200 [] for invalid products
* **Severity / priority:** S4 / P3 · **Category:** consistency · **Linked:** FR-11
* **Steps:** `GET /api/stock/products/999999/entries` (also `6` = inactive, `0`, `-99`).
* **Expected:** 400 "Product does not exist or is inactive", as `GET /stock/products/{id}` returns.
* **Actual:** 200 `[]`, which looks like "exists, no stock".
* **Root cause:** `StockApiController::ProductStockEntries` L649-657 has no `ProductExists` check.
* **Evidence:** `API-EP-ENT-PID-I-{NON-EXISTING-PRODUCT,INACTIVE-PRODUCT,BELOW-RANGE}`, `API-BVA-ENT-PID-MIN-BELOW`.
* **Fix:** check the product exists first.

### D-A2-14 — Misleading error "No transaction was found by the given transaction id"
* **Severity / priority:** S4 / P3 · **Category:** error handling · **Linked:** FR-08, BR-03
* **Steps:** (a) `POST …/2/consume {"amount":1,"stock_entry_id":"sqe-no-such-entry"}`. (b) `POST …/5/consume {"amount":1200}` (flour gross unchanged).
* **Expected:** 400 with a message about the stock entry / the zero amount.
* **Actual:** 400 "No transaction was found by the given transaction id". Status and state are correct; the message is not.
* **Root cause:** when nothing matches, `ConsumeProduct` writes no booking but still returns a new transaction id. The controller then calls `StockTransactions`, and that call throws (L798-806).
* **Evidence:** API-RR-08, API-RR-10.
* **Fix:** validate the entry / amount before consuming, and throw a specific message.

### D-A2-15 — 401 responses have no JSON error body
* **Severity / priority:** S4 / P3 · **Category:** API conformance · **Linked:** FR-10
* **Steps:** `GET /api/stock/products/1` without `GROCY-API-KEY`, or with an unknown key.
* **Expected:** 401 with `application/json` `{"error_message": "..."}` (consistent error schema).
* **Actual:** 401, `Content-Type: text/html; charset=UTF-8`, empty body.
* **Root cause:** `BaseAuthMiddleware.php` L51 `return $response->withStatus(401);`.
* **Evidence:** API-SEC-06 (`Content-Type='text/html; charset=UTF-8' body=''`).
* **Fix:** write a JSON error body.

### D-A2-16 — Consume with `stock_entry_id` checks the amount against the product total (code review CR-01, confirmed)
* **Severity / priority:** S2 / P1 · **Category:** functional / data integrity · **Linked:** FR-08, FR-06, BR-01
* **Steps:** purchase 5 SQE Keyboard due 2029-01-01, then 5 due 2031-01-01 (entry X). Send `POST /api/stock/products/1/consume {"amount":7,"stock_entry_id":"<X>"}`.
* **Expected:** 400 (entry X holds only 5) with no change, or exactly 7 consumed.
* **Actual:** **200**, and only **5** are consumed (one booking −5). The client believes 7 were removed.
* **Root cause:** `StockService::ConsumeProduct` L405-421. The candidate list is filtered to the chosen entry, but the limit check uses `$productStockAmountTotal` (the whole product / location). The loop L428-511 ends when the entries run out while `$amount` is still > 0, and success is returned anyway.
* **Evidence:** API-RR-13 (`status 200; requested 7 from an entry holding 5, consumed 5.0`).
* **Fix:** compute the available amount from the filtered entries, and fail if `$amount > 0` after the loop.

---

### Observation for Area 3 (not a test failure here) — CR-04: no DB transaction around add / consume / undo
`StockService::AddProduct` (L249-276: `stock_log` row saved, then `stock` row saved), `ConsumeProduct` (L449-507:
booking saved, then stock row deleted/updated per entry) and `UndoBooking` write in separate statements without
`beginTransaction()`. Only `MergeProducts` (L1702) and `CompactStockEntries` (L1793) use transactions. A crash between
the statements would leave a booking without a stock change (or vice versa). Area 2 cannot provoke a partial write
through the API; Area 3's recovery test covers it.
