# Viva guide — Member 2 (24P-3039): UC-03 Consume stock, UC-04 Consume with options

Specs: `docs/sqe/usecases/UC-03-consume-stock.md`, `UC-04-consume-with-options.md`.
Tests: `tests/team/e2e/member2-24P-3039/uc03.spec.ts`, `uc04.spec.ts`. Run only mine:
`cd tests/team && npx playwright test -c e2e/playwright.config.ts e2e/member2-24P-3039`.

## How every test works
Golden DB restored before each test (`freshDb` fixture → `grocyctl.py reset e2e`), UI login, flow in
the browser, then **UI assertions** (toast, `max` limit, field validity, journal row) and
**postconditions via API** (`stock_amount`, entries per `stock_id`, consume bookings with amount,
location, stock_id, spoiled). A network recorder proves that rejected forms sent **no** consume request.

## UC-03 — flows and assertions
| Test | What happens | Key assertions |
|---|---|---|
| UC-03-MAIN | Consume 2 of 5 mice | default location Warehouse, limit `max=5`; toast "Removed 2 Pieces of SQE Mouse from stock"; stock 3; one consume booking −2, spoiled 0, Warehouse, user manager; journal row "-2 Pieces / Consume" |
| UC-03-ALT1 | Consume all 5 (upper boundary) | field valid at 5; stock 0, no entries; product disappears from `/consume` |
| UC-03-ALT2 | 3 (due 2031) + 3 (due 2030), consume 4 | FIFO by due date: bookings [(2030 entry, −3), (2031 entry, −1)], one transaction; 2031 entry keeps 2 |
| UC-03-EXC1 | 6 > 5 | field invalid "… between 0.0001 and 5 …"; no request; stock 5; no consume booking |
| UC-03-EXC2 | 0 | field invalid; no request; unchanged |
| UC-03-EXC3 | Another user consumes 3 after the form loaded; actor sends 4 | page limit stale (valid); server rejects; error toast; details dialog "Amount to be consumed cannot be > current unopened stock amount"; stock 2; bookings identical to before |
| UC-03-EXC3-D | same, checks the visible text | **D-UC-03** — visible toast says "probably this item already exists". `test.fail()` |

## UC-04 — flows and assertions
Precondition arranged via API: Keyboard W-early 2 @ Warehouse (2030-01-01), W-late 2 @ Warehouse (2031-01-01), P 3 @ Pantry.
| Test | What happens | Key assertions |
|---|---|---|
| UC-04-MAIN | Location Pantry, consume 2 | location list = "", "Warehouse (Default location)", "Pantry"; limit 3 at Pantry; amounts per stock_id {W-early 2, W-late 2, P 1}; booking at Pantry with P's stock_id |
| UC-04-ALT1 | Specific entry W-late, consume 1 | first list entry is the FIFO choice (2030); after consume {2, 1, 3}; booking stock_id = W-late |
| UC-04-ALT2 | Spoiled, 1 mouse | booking spoiled = 1; journal shows "Spoiled"; stock 4 |
| UC-04-EXC1 | 4 at Pantry (only 3 there, 7 in total) | field invalid "… between 0.0001 and 3 …"; no request; nothing changed; direct API call with location → 400 |
| UC-04-EXC2 | Specific entry (2 pcs), amount 3 | **D-UC-04** — expected rejection; actual: limit reset to 4 on keyup, server books −2, toast "Removed 3 Pieces". `test.fail()` |

## Likely examiner questions
* **Why two checks for "more than stock" (EXC1 and EXC3)?** The limit exists twice: in the browser (`max`) and in `StockService::ConsumeProduct`. EXC1 hits the client check (no request leaves the page), EXC3 creates a stale page so the server check is the one that protects the data. Both must keep the stock unchanged.
* **What is FIFO here exactly?** Grocy's default rule: opened first, then first **due** first, then first in. In ALT2 the 2031 entry was bought first but the 2030 entry is due first — it is used first, which shows the rule is by due date, not purchase order.
* **What is D-UC-04 and why S2?** With "Use a specific stock item", typing in the amount field re-runs `RefreshForm()` (via a `change` on the unit field) which sets the limit from the whole location, so 3 is accepted. The server only checks total/location stock, consumes the 2 pieces of the entry and silently drops the rest, but answers 200; the UI claims 3 were removed. Wrong quantity in the books without any error → data integrity, high severity.
* **How do you prove no request was sent?** `ui.recordApiCalls` listens to every browser request; the list of `/consume` POSTs must be empty.
* **Boundary values?** 0 (invalid), 5 = stock (valid, ALT1), 6 = stock+1 (invalid); at location level 3 valid / 4 invalid; entry level 2 / 3.
* **Why is the spoiled flag checked in the journal too?** FR-07 says the booking stores the flag; the API shows `spoiled = 1` and the journal is where users see it.
