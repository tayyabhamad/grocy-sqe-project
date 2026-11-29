# UC-03 — Consume stock

| Field | Value |
|---|---|
| ID | UC-03 |
| Owner | Member 2 — 24P-3039 |
| Workflow | W2 Consume (`/consume`, `POST /api/stock/products/{id}/consume`) |
| Primary actor | Inventory Manager (`manager`, `STOCK_CONSUME` via `STOCK`) |
| Secondary actor | Grocy (consume page, stock service); another user changing the same stock concurrently (EXC3) |
| Trigger | Goods are used / sold and must be removed from stock |
| Goal | The product's stock is reduced by the consumed amount, first-due-first-out, with a consume booking |
| Traceability | **FR-05**, **FR-06**, **BR-01**, FR-11 |
| Automation | `tests/team/e2e/member2-24P-3039/uc03.spec.ts` |

## Preconditions
| ID | Precondition |
|---|---|
| PRE-1 | Actor logged in with `STOCK_CONSUME`. |
| PRE-2 | Product is active and has stock > 0 (only such products are offered on `/consume`). Seed: *SQE Mouse* 5 pieces in one entry at Warehouse. |
| PRE-3 | For ALT2: SQE Keyboard has two entries arranged through the API — 3 due 2031-01-01 (bought first) and 3 due 2030-01-01. |

## Postconditions
| ID | Postcondition (success) |
|---|---|
| POST-1 | `stock_amount` decreased by exactly the consumed amount. |
| POST-2 | One `consume` booking per affected stock entry, negative amount, `spoiled = 0`, `user_id` = actor, all with one `transaction_id`. |
| POST-3 | Entries are used opened-first, then **first due first out**; fully used entries are deleted. |
| POST-4 | Toast "Removed *n unit* of *product* from stock" with Undo; the booking appears in the stock journal. |

**Failure postcondition:** stock entries and journal are unchanged; no consume booking.

## Main success flow (UC-03-MAIN)
1. Actor opens **Consume** and selects *SQE Mouse*.
2. System proposes the default location (*Warehouse*) and limits the amount to the available 5.
3. Actor enters **2** and presses **OK**.
4. System books the consume and shows "Removed 2 Pieces of SQE Mouse from stock".
5. Stock is 3; the journal shows a "Consume" row with "-2 Pieces".

## Alternative flows
| ID | Branches at | Flow | Expected result |
|---|---|---|---|
| UC-03-ALT1 | step 3 | Actor consumes the **whole stock** (5 = upper boundary of BR-01). | Accepted; stock 0, no entries; after reload the product is no longer offered on `/consume`. |
| UC-03-ALT2 | step 1 | Stock is spread over two entries; actor consumes **4** keyboards. | Earlier-due entry (2030-01-01) is used up (−3), the later one gives −1 and keeps 2; two bookings in one transaction (FR-05). |

## Exception flows
| ID | Branches at | Flow | Expected result |
|---|---|---|---|
| UC-03-EXC1 | step 3 | Amount **6 > 5** (BR-01 upper boundary + 1). | Amount field invalid ("… between 0.0001 and 5 …"); no request; stock 5, no consume booking (FR-06). |
| UC-03-EXC2 | step 3 | Amount **0** (BR-01 lower boundary). | Field invalid; no request; stock unchanged. |
| UC-03-EXC3 | between 2 and 3 | Another user consumes 3 mice after the form was loaded; actor submits **4** (page still allows 5). | Server rejects (FR-06); error toast whose details say "Amount to be consumed cannot be > current unopened stock amount…"; stock stays 2; no new booking. The visible toast text is misleading ("Error while saving, probably this item already exists") → **D-UC-03**, checked by `UC-03-EXC3-D` (`test.fail`). |

## Notes
* The consume limit is enforced twice: client side (`max` on the amount field) and server side (`StockService::ConsumeProduct`). EXC1/EXC2 hit the client check, EXC3 the server check — this is why EXC3 exists.
* Cosmetic: the boundary message reads "This must between 0.0001 and 5 …" (missing "be"), see D-UC-08.
