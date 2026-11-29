# UC-02 — Undo a stock booking from the stock journal

| Field | Value |
|---|---|
| ID | UC-02 |
| Owner | Member 1 — 23I-0053 |
| Workflow | W1 + W2 (undo is part of both workflows) — `/stockjournal`, toast *Undo* button, `POST /api/stock/bookings/{id}/undo`, `POST /api/stock/transactions/{id}/undo` |
| Primary actor | Inventory Manager (`manager`, needs `STOCK_EDIT`, inherited from `STOCK`) |
| Secondary actor | Grocy (stock journal, stock service) |
| Trigger | A purchase or consume was booked by mistake |
| Goal | The booking is reversed exactly once and the stock returns to the state before the booking |
| Traceability | **FR-09**, **BR-04** (state machine Active → Undone), FR-01, FR-05, FR-11 |
| Automation | `tests/team/e2e/member1-23I-0053/uc02.spec.ts` |

## Preconditions
| ID | Precondition |
|---|---|
| PRE-1 | Actor logged in with `STOCK_EDIT`. |
| PRE-2 | The booking to undo exists and is **Active** (`undone = 0`). Arranged per test through the API (e.g. purchase of 10 SQE Keyboard at Warehouse). |
| PRE-3 | No later dependent booking (with a `correlation_id`, e.g. a transfer) exists on the same stock entry. |

## Postconditions
| ID | Postcondition (success) |
|---|---|
| POST-1 | The booking has `undone = 1` and an `undone_timestamp`. |
| POST-2 | Purchase undone → its stock entry is removed; consume undone → the consumed amount is added back to the **same** `stock_id`. `stock_amount` equals the value before the booking. |
| POST-3 | Journal row is greyed, product name struck through, "Undone on …" shown, undo button disabled (also after reload). |
| POST-4 | Toast "Booking successfully undone" (journal) or "Transaction successfully undone" (toast Undo). |

**Failure postcondition:** booking state and stock unchanged; an error toast states the reason.

## Main success flow (UC-02-MAIN)
1. (Precondition) 10 SQE Keyboard were purchased; stock 10.
2. Actor opens **Stock journal**; the purchase row is listed (product, amount, "Purchase").
3. Actor clicks the row's **Undo** button.
4. System undoes the booking, shows "Booking successfully undone", greys/strikes the row and disables its undo button.
5. Stock of SQE Keyboard is 0; no stock entries remain (POST-1…POST-4).

## Alternative flows
| ID | Branches at | Flow | Expected result |
|---|---|---|---|
| UC-02-ALT1 | step 1 | The booking is a **consume** (2 of 5 SQE Mouse). | After undo the 2 pieces return to the same stock entry; stock 5; the purchase booking stays Active. |
| UC-02-ALT2 | step 2 | Actor purchases 3 keyboards on `/purchase` and clicks **Undo** in the confirmation toast. | "Transaction successfully undone"; booking undone = 1; stock 0. |
| UC-02-ALT3 | step 2 | Actor consumes 1 mouse on `/consume` and clicks **Undo** in the confirmation toast. | "Transaction successfully undone"; consume booking undone = 1; stock back to 5. |

## Exception flows
| ID | Branches at | Flow | Expected result |
|---|---|---|---|
| UC-02-EXC1 | step 3 | The booking was **already undone** in another session after the journal was opened (stale page). | Error toast "Booking does not exist or was already undone" (BR-04: Undone → anything is not allowed); booking still undone once; stock not reverted twice; after reload the button is disabled. |
| UC-02-EXC2 | step 1 | A **dependent booking** exists: 4 of the 10 keyboards were transferred to Pantry. | Error toast "Booking has subsequent dependent bookings, undo not possible"; booking stays Active; stock 10 (6 Warehouse + 4 Pantry). |
| UC-02-EXC3 | step 1 | The purchased entry was **partly consumed** (consume 4 of 10). Assumption A-02: undo must be refused because stock and journal would disagree. | **Defect D-UC-01**: Grocy accepts the undo — stock becomes 0 while the consume booking of 4 stays Active. Test marked `test.fail()` and kept as regression check. |

## Business rule BR-04 (state machine)
```
Active (undone=0) --undo--> Undone (undone=1)         allowed (MAIN, ALT1-3)
Undone            --undo--> (refused)                  EXC1
Active with later dependent booking --undo--> refused  EXC2 (transfer)  / EXC3 should be refused (D-UC-01)
```
