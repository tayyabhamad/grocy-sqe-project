# Viva guide — Member 1 (23I-0053): UC-01 Receive purchased stock, UC-02 Undo a stock booking

Specs: `docs/sqe/usecases/UC-01-receive-purchased-stock.md`, `UC-02-undo-stock-booking.md`.
Tests: `tests/team/e2e/member1-23I-0053/uc01.spec.ts`, `uc02.spec.ts`. Run only mine:
`cd tests/team && npx playwright test -c e2e/playwright.config.ts e2e/member1-23I-0053`.

## How every test works (say this first)
1. Fixture `freshDb` (support/fixtures.ts) runs `grocyctl.py reset e2e` → golden seed DB, so each test starts from the documented data (Keyboard 0, Mouse 5, Flour 1000 g …).
2. Login through the real login form (`support/ui.ts › login`).
3. The flow is performed in the browser (product picker typed like a user, then the suggestion clicked).
4. Two kinds of assertions: **UI result** (toast text, field validity, journal row) and **postconditions** read back with the REST API (`stock_amount`, `/entries`, `stock_log` bookings, `undone`).
5. The API is only used to arrange preconditions (e.g. an earlier purchase) and to read back.

## UC-01 — flows and what is asserted
| Test | What happens | Key assertions |
|---|---|---|
| UC-01-MAIN | Buy 10 Keyboards, price 25 | defaults proposed (Warehouse, Never overdue = 2999-12-31); toast "Added 10 Pieces of SQE Keyboard to stock"; form cleared; stock 10; 1 entry {10, Warehouse, 2999-12-31, price 25}; 1 purchase booking, undone 0, same stock_id, user = manager |
| UC-01-ALT1 | Milk, due date untouched | field pre-filled with server-today + 7 (FR-02); stored entry has that date and Fridge |
| UC-01-ALT2 | Milk into Freezer | due date switches to today + 30 (BR-02 freezer branch); entry at Freezer |
| UC-01-ALT3 | Total price 100 for 4 | hint "per Piece"; stored unit price 25 |
| UC-01-EXC1 | Amount 0 | field invalid, message mentions 0.0001; **no `/add` request** (network recorder); stock 0, no entry, no booking |
| UC-01-EXC2 | Inactive "SQE Discontinued" | not in the picker, no suggestion, picker error "This product is not in stock", OK → "You have to select a product", no request; direct API call → 400 "Product does not exist or is inactive"; nothing stored |

## UC-02 — flows and what is asserted
| Test | What happens | Key assertions |
|---|---|---|
| UC-02-MAIN | Undo a purchase of 10 in the journal | toast "Booking successfully undone"; row muted + struck through + "Undone on"; button disabled (also after reload); booking undone = 1 + timestamp; stock 0, no entries |
| UC-02-ALT1 | Undo a consume of 2 mice | stock back to 5 on the **same stock_id**; consume undone, purchase still active |
| UC-02-ALT2 | Undo from purchase toast | "Transaction successfully undone"; booking undone; stock 0 |
| UC-02-ALT3 | Undo from consume toast | consume undone; stock 5 |
| UC-02-EXC1 | Booking undone in another session, then clicked | error toast "Booking does not exist or was already undone"; still undone once; stock not changed twice |
| UC-02-EXC2 | Transfer after purchase | error toast "Booking has subsequent dependent bookings, undo not possible"; booking active; stock 6 Warehouse + 4 Pantry |
| UC-02-EXC3 | Consume 4 after purchase, undo purchase | **D-UC-01** — expected refusal, actual: undo accepted, stock 0, consume still active. `test.fail()` |

## Likely examiner questions
* **Why is UC-02-EXC3 "passing" if it found a defect?** It is marked `test.fail()`: Playwright reports it as an *expected failure*. The run output shows `x` for it and it is counted as passed; if somebody fixes the bug the test passes unexpectedly and the run goes red, reminding us to remove `test.fail` and close D-UC-01.
* **How do you know the failure is the defect and not a broken selector?** The test waits for the outcome toast, saves a screenshot (`screenshots/UC-02-EXC3_D-UC-01_undo-after-consume.png`) and records the observed values (undone=1, stock=0) as an annotation in the JUnit/JSON report before the expected assertions. (In the first full run the outcome wait used a wrong toast selector — Grocy's toasts have class `alert`, not `toast` — we fixed it and re-ran; documented in automation.md.)
* **Why is the defect real?** BR-04 says undo is refused when later dependent bookings exist; a partial consume depends on the purchased entry. The code only counts bookings with a `correlation_id` (transfers), consume bookings have none. Assumption A-02 in the test basis.
* **Pre-/postconditions — where are they checked?** Preconditions in `beforeEach` (stock 0, no bookings) or arranged via API; postconditions by API read-back after the UI step.
* **Why compute "today" from the server?** The due date default is derived from "today"; the browser time zone is set to the PHP zone (UTC) in the config and the expected date comes from `/api/system/time`, so the test does not break around midnight or in another time zone.
* **Boundary values in UC-01?** Amount 0 (just outside, BR-01 `> 0`); the valid side is covered by MAIN/ALT with 2–10.
* **Why not test the server's default due date through the UI?** The due-date field is required in the UI, so the browser always sends a date; the server-side branch of FR-02 is exercised by the API suite. UC-01 checks the browser prefill + what is stored.
