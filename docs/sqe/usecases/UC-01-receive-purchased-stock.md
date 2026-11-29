# UC-01 — Receive purchased stock

| Field | Value |
|---|---|
| ID | UC-01 |
| Owner | Member 1 — 23I-0053 |
| Workflow | W1 Purchase (`/purchase`, `POST /api/stock/products/{id}/add`) |
| Primary actor | Inventory Manager (`manager`, permission `STOCK`) — the Purchasing Clerk follows the same flow (see UC-06) |
| Secondary actor | Grocy (purchase page, stock service, SQLite) |
| Trigger | Purchased goods arrive and have to be booked into stock |
| Goal | The received quantity becomes part of the product's stock (shared record) with correct due date, price and location |
| Traceability | **FR-01**, **FR-02**, **FR-03**, BR-01, BR-02, FR-11 (read-back) |
| Automation | `tests/team/e2e/member1-23I-0053/uc01.spec.ts` |

## Preconditions
| ID | Precondition |
|---|---|
| PRE-1 | The actor is logged in and has `STOCK_PURCHASE` (manager inherits it through `STOCK`). |
| PRE-2 | The product exists and is **active** (`active = 1`) and has its own stock (`no_own_stock = 0`). |
| PRE-3 | Golden seed data loaded: *SQE Keyboard* stock 0 and no bookings; *SQE Milk* stock 0 (default due 7 days, 30 days after freezing); location *Freezer* has `is_freezer = 1`. |
| PRE-4 | Grocy feature flags default (price, location, due-date and freezing tracking on). |

## Postconditions
| ID | Postcondition (success) |
|---|---|
| POST-1 | A new `stock` row exists with the entered amount, location, due date and unit price. |
| POST-2 | Exactly one `stock_log` booking of type `purchase`, `undone = 0`, same `stock_id`, `user_id` = actor. |
| POST-3 | `stock_amount` of the product (GET `/api/stock/products/{id}`) increased by the amount. |
| POST-4 | The page shows the toast "Added *n unit* of *product* to stock" with an **Undo** button and is reset for the next item. |

**Failure postcondition (exception flows):** no `stock` row and no booking are created; `stock_amount` is unchanged; the actor sees why.

## Main success flow (UC-01-MAIN)
1. Actor opens **Purchase**.
2. Actor types "SQE Keyboard" in the product field and selects the suggestion.
3. System loads the product and proposes the defaults: location *Warehouse*, due date *Never overdue* (2999-12-31, because `default_best_before_days = -1`), quantity unit *Piece*.
4. Actor enters amount **10** and unit price **25**.
5. Actor presses **OK**.
6. System validates the form, posts the purchase, shows "Added 10 Pieces of SQE Keyboard to stock" and clears the form.
7. Stock of SQE Keyboard is 10 (POST-1…POST-4).

## Alternative flows
| ID | Branches at | Flow | Expected result |
|---|---|---|---|
| UC-01-ALT1 | step 3–4 | Actor purchases *SQE Milk* (2 packs) **without touching the due date**. | System pre-fills today + 7 days (FR-02, BR-02 "> 0 days" branch); the stored entry has that due date and location *Fridge*. |
| UC-01-ALT2 | step 4 | Actor changes the location to **Freezer** before submitting 3 packs of milk. | Due date switches to today + 30 days (BR-02 freezer branch: freezing on AND location given AND freezer AND days ≥ −1); entry stored at Freezer with that date. |
| UC-01-ALT3 | step 4 | Actor enters the **total price** (100 for 4 keyboards) and selects *Total price*. | Hint "means … per Piece"; stored unit price = 100 / 4 = 25. |

## Exception flows
| ID | Branches at | Flow | Expected result |
|---|---|---|---|
| UC-01-EXC1 | step 4 | Actor enters amount **0** (BR-01 lower boundary). | Amount field invalid with "This cannot be lower than 0.0001 …"; no request to `/add`; no toast; stock and journal unchanged (FR-03). |
| UC-01-EXC2 | step 2 | Actor types the inactive product "SQE Discontinued". | No suggestion; the picker shows "This product is not in stock" and no product is selected; OK gives "You have to select a product"; no request. The same purchase sent to the API is rejected with 400 "Product does not exist or is inactive" (FR-03). Stock unchanged. |

## Business rules / notes
* BR-01: amount must be > 0 (client `min = 0.0001`, server `Amount can't be <= 0`).
* BR-02 is implemented twice: in the browser (`PrefillBestBeforeDate`, purchase.js) and on the server (`StockService::AddProduct`). Through the UI the server default is never used because the due-date field is required; the server branch is covered by the API suite.
* Observation for EXC2: the wording "not in stock" is shown for an *inactive* product (minor wording issue, recorded as D-UC-07).
