# Defects found by the use-case (E2E) suite

Source: Playwright suite `tests/team/e2e/` against Grocy 4.7.1 (instance `e2e`, port 18082, golden seed
restored before every test). Every defect has an executable check marked `test.fail()` (or, for the
cosmetic ones, an assertion of the actual text) so it shows up in each run and turns red when fixed.
Evidence paths are relative to `docs/sqe/evidence/e2e/`; `observed` values come from the JUnit/JSON
report properties of the final run (`junit-e2e.xml`, `results-e2e.json`, `run-final.txt`).

Severity: S1 critical … S4 cosmetic. Priority: P1 fix first … P3 later.

| ID | Title | Sev | Prio | Category | Linked | Test |
|---|---|---|---|---|---|---|
| D-UC-01 | Undo of a purchase is accepted although its stock entry was already partly consumed | S2 | P1 | Functional — data integrity / state transition | FR-09, BR-04, A-02 | UC-02-EXC3 |
| D-UC-02 | Tare-weight purchase with gross = tare + stock is accepted by the page, rejected by the server, and no message is shown | S3 | P2 | Functional — error handling / boundary mismatch | FR-04, BR-03 | UC-05-EXC2 |
| D-UC-03 | Every consume rejection is shown as "Error while saving, probably this item already exists" | S3 | P2 | Usability — misleading error message | FR-06 | UC-03-EXC3-D |
| D-UC-04 | Consume from a specific stock entry: amount above the entry is not blocked, server books less than requested and reports success | S2 | P1 | Functional — data integrity / validation | FR-08, FR-06, BR-01 | UC-04-EXC2 |
| D-UC-05 | Clerk without STOCK_CONSUME gets a fully usable consume form; the 403 is shown as "probably this item already exists" | S3 | P2 | Security / usability — authorization feedback | FR-10 | UC-06-EXC1-D |
| D-UC-06 | 403 error responses disclose stack trace and absolute server paths | S3 | P2 | Security — information disclosure | FR-10, A-03 | UC-06-EXC3-D |
| D-UC-07 | Typing an inactive product on the purchase page says "This product is not in stock" | S4 | P3 | Usability — wording | FR-03 | UC-01-EXC2 |
| D-UC-08 | Validation text "This must between … and …" (word "be" missing) | S4 | P3 | Cosmetic — text | BR-01 | UC-03-EXC1, UC-04-EXC1, UC-05-EXC3/4 |

---

## D-UC-01 — Undo of a partly consumed purchase is accepted
* **Severity / priority:** S2 / P1 · **Category:** functional, data integrity (BR-04 state machine) · **Linked:** FR-09, BR-04, assumption A-02
* **Steps:** 1. As manager purchase 10 *SQE Keyboard* (Warehouse). 2. Consume 4 (stock 6). 3. Open *Stock journal*, click **Undo** on the purchase row.
* **Expected:** refused like any dependent booking ("Booking has subsequent dependent bookings, undo not possible"); purchase stays Active; stock 6.
* **Actual:** "Booking successfully undone"; the stock entry (6 pieces) is deleted → stock 0, while the consume booking of −4 stays Active. Journal (+10 undone, −4 active) no longer explains the stock; undoing the consume afterwards would create 4 pieces out of nothing.
* **Cause (code):** `StockService::UndoBooking` counts later bookings only when `correlation_id IS NOT NULL OR correlation_id != :3`; consume bookings have `correlation_id = NULL`, so they are never "dependent". (Transfers have a correlation id, therefore UC-02-EXC2 is correctly refused.)
* **Evidence:** `screenshots/UC-02-EXC3_D-UC-01_undo-after-consume.png`; test `UC-02-EXC3` (expected failure) with `observed` property in `junit-e2e.xml`; reproduced manually via API during exploration (purchase 5 mouse, consume 4, undo purchase → HTTP 204, stock 0).

## D-UC-02 — Silent rejection of a tare-weight purchase at the boundary
* **Severity / priority:** S3 / P2 · **Category:** error handling, client/server boundary mismatch · **Linked:** FR-04, BR-03
* **Steps:** 1. Purchase page, select *SQE Flour Jar* (tare 200 g, stock 1000 g). 2. Enter gross **1200** (= tare + stock). 3. Press OK.
* **Expected:** either the field is invalid (rule says gross must be **>** tare + stock) or the server message "The amount cannot be lower or equal than the defined tare weight + current stock amount" is shown.
* **Actual:** the field is valid (`min="1200"` is inclusive), `POST /add` returns **400**, the page shows **nothing** (no toast, no field error) — the error callback in `public/viewjs/purchase.js` only calls `console.error`. Stock is correctly unchanged.
* **Evidence:** `screenshots/UC-05-EXC2_D-UC-02_silent-rejection.png`; `observed` property of UC-05-EXC2 (`POST /add statuses=[400]; toasts=0; amount field valid=true`).

## D-UC-03 — Misleading consume error message
* **Severity / priority:** S3 / P2 · **Category:** usability, error message · **Linked:** FR-06
* **Steps:** 1. Open Consume, select *SQE Mouse* (5). 2. In another session consume 3. 3. Enter 4 and press OK.
* **Expected:** a message that the amount exceeds the available stock.
* **Actual:** toast "Error while saving, probably this item already exists — Click to show technical details"; only the details dialog shows "Amount to be consumed cannot be > current unopened stock amount …". Same generic text for every consume failure (also the 403 of D-UC-05). Data are correct (stock unchanged, verified by UC-03-EXC3).
* **Evidence:** `screenshots/UC-03-EXC3-D_D-UC-03_misleading-error.png`; `observed` property of UC-03-EXC3-D.

## D-UC-04 — Specific stock entry: over-consume reported as success, less booked
* **Severity / priority:** S2 / P1 · **Category:** functional, data integrity · **Linked:** FR-08, FR-06, BR-01
* **Steps:** 1. SQE Keyboard: entries 2 @ Warehouse (due 2030-01-01), 2 @ Warehouse (due 2031-01-01), 3 @ Pantry. 2. Consume page, select the product, tick *Use a specific stock item*, choose the 2031 entry (amount limit shown: 2). 3. Type **3**, press OK.
* **Expected:** amount rejected (only 2 in the chosen entry), nothing booked.
* **Actual:** typing in the amount field resets the limit to the location total (`max` 2 → 4), the request is sent, the server returns 200 and books **−2** only, the page says "Removed **3** Pieces of SQE Keyboard from stock". Stock 7 → 5 instead of a rejection; the user believes 3 were booked.
* **Cause (code):** client — `productamountpicker.js` keyup triggers `change` on `#qu_id`, whose handler `RefreshForm()` (consume.js) sets `max` from the location sum and ignores the selected entry; server — `ConsumeProduct` compares the amount only with the total/location stock, then stops the loop over the (single) specific entry with an unconsumed remainder and no error.
* **Evidence:** `screenshots/UC-04-EXC2_D-UC-04_specific-entry-over-consume.png`; `observed` property of UC-04-EXC2 (`max after typing=4.0000; requests=[POST …/consume]; toast="Removed 3 Pieces…"; consume bookings=[-2]; stock=5`); API reproduction during exploration (stock_entry_id + amount 3 → 200, booking −2).

## D-UC-05 — Consume form usable without permission
* **Severity / priority:** S3 / P2 · **Category:** security/usability (authorization feedback) · **Linked:** FR-10
* **Steps:** 1. Log in as `clerk` (STOCK_PURCHASE only). 2. Open `/consume` by URL (menu item is greyed). 3. Select SQE Mouse, amount 1, OK.
* **Expected:** page not offered (or read-only) and/or a clear "permission missing" message.
* **Actual:** page renders with enabled OK button; the API correctly answers **403** and nothing changes (UC-06-EXC1 passes), but the toast says "Error while saving, probably this item already exists".
* **Evidence:** `screenshots/UC-06-EXC1-D_D-UC-05_clerk-consume-message.png`; `observed` property of UC-06-EXC1-D (`OK button enabled for clerk=true`).

## D-UC-06 — Stack trace in 403 response
* **Severity / priority:** S3 / P2 · **Category:** security, information disclosure · **Linked:** FR-10, A-03 · *may duplicate a finding of the security suite — coordinator to merge*
* **Steps:** `POST /api/stock/products/2/consume` with the clerk's API key, body `{"amount":1}`.
* **Expected:** 403 with `error_message` only.
* **Actual:** 403 body (≈6 kB) contains `error_details.stack_trace`, `file` and `line` with absolute paths of the server installation.
* **Evidence:** attachment `403-response-body.json` of UC-06-EXC3-D in the HTML report; `observed` property (`has stack_trace=true`).

## D-UC-07 — "Not in stock" for an inactive product
* **Severity / priority:** S4 / P3 · **Category:** usability, wording · **Linked:** FR-03
* **Steps:** Purchase page, type "SQE Discontinued" in the product field, move to the next field.
* **Expected:** message that the product is inactive / not purchasable.
* **Actual:** "This product is not in stock" (the purchase page lists products regardless of stock, so the text is wrong here). Purchase is correctly impossible.
* **Evidence:** UC-01-EXC2 asserts the actual text (passes) — `run-final.txt`, `junit-e2e.xml`.

## D-UC-08 — Grammar error in amount validation text
* **Severity / priority:** S4 / P3 · **Category:** cosmetic · **Linked:** BR-01
* **Actual:** "This must between 0.0001 and 5 and needs to be a valid number with max. 4 decimal places" (missing "be").
* **Evidence:** `screenshots/UC-03-EXC1_amount-above-stock.png`.
