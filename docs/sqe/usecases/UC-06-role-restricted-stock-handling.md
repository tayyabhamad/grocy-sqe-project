# UC-06 — Role-restricted stock handling: Purchasing Clerk vs Inventory Manager

| Field | Value |
|---|---|
| ID | UC-06 |
| Owner | Member 3 — 24I-3061 |
| Workflow | W1 + W2 seen from the permission model (`STOCK_PURCHASE`, `STOCK_CONSUME`, `STOCK_EDIT`) |
| Primary actor | Purchasing Clerk (`clerk`, **only** `STOCK_PURCHASE`) |
| Secondary actors | Inventory Manager (`manager`, `STOCK`); Grocy permission check (`User::CheckPermission`) |
| Trigger | The clerk receives goods and tries to perform further stock actions |
| Goal | The clerk can receive and view stock, but every consume/undo attempt is refused with HTTP 403 and changes nothing; the manager can continue with the clerk's stock |
| Traceability | **FR-10**, FR-11, FR-01, FR-05, FR-09; assumption A-03 |
| Automation | `tests/team/e2e/member3-24I-3061/uc06.spec.ts` |

## Preconditions
| ID | Precondition |
|---|---|
| PRE-1 | Users from the seed: `clerk` (`STOCK_PURCHASE`), `manager` (`STOCK`). |
| PRE-2 | Seed stock: SQE Mouse 5, SQE Keyboard 0. For ALT1/ALT2/EXC2 the clerk's purchase of 5 keyboards is arranged through the API with the clerk's key. |

## Postconditions
| ID | Postcondition |
|---|---|
| POST-1 | Clerk purchase: booking `user_id` = clerk, stock +5. |
| POST-2 | Every refused action: HTTP 403 with `Permission missing: <PERMISSION>`, stock and bookings unchanged. |
| POST-3 | The journal shows who did what ("Colin Clerk", "Maya Manager"). |

## Main success flow (UC-06-MAIN)
1. Clerk logs in and opens **Purchase** (menu item enabled).
2. Clerk selects *SQE Keyboard*, enters **5**, presses **OK**.
3. System shows "Added 5 Pieces of SQE Keyboard to stock"; stock 5; booking user = clerk.

## Alternative flows
| ID | Branches at | Flow | Expected result |
|---|---|---|---|
| UC-06-ALT1 | after step 3 | Clerk opens **Stock overview** (FR-11). | Keyboard 5 and Mouse 5 are shown; the consume buttons of the rows and the *Consume* menu item are rendered disabled; nothing changes. |
| UC-06-ALT2 | after step 3 | **Manager** logs in and consumes 2 of the clerk's keyboards. | Allowed; stock 3; consume booking uses the clerk's stock entry, `user_id` = manager; journal shows "Colin Clerk" and "Maya Manager". |

## Exception flows
| ID | Branches at | Flow | Expected result |
|---|---|---|---|
| UC-06-EXC1 | ALT1 | Clerk opens `/consume` directly (page is reachable) and submits 1 SQE Mouse. | Request answered **403**; error toast, details "Permission missing: STOCK_CONSUME"; stock 5, no consume booking. **D-UC-05**: the form is fully usable and the visible message is "Error while saving, probably this item already exists" (checked by `UC-06-EXC1-D`, `test.fail`). |
| UC-06-EXC2 | ALT1 | Clerk clicks **Undo** on own purchase in the stock journal. | Error toast "Permission missing: STOCK_EDIT"; booking stays Active; stock 5. |
| UC-06-EXC3 | – | Clerk calls `POST /api/stock/products/2/consume` and `POST /api/stock/bookings/1/undo` with his API key (bypassing the UI). | HTTP 403 with `Permission missing: STOCK_CONSUME` / `STOCK_EDIT`; nothing changes. **D-UC-06** (A-03): the 403 body contains `error_details.stack_trace` with absolute server paths (checked by `UC-06-EXC3-D`, `test.fail`). |

## Permission matrix exercised
| Action | clerk | manager | Test |
|---|---|---|---|
| Purchase (UI) | allowed | allowed | MAIN / UC-01 |
| View stock overview | allowed | allowed | ALT1 |
| Consume (UI) | **403** | allowed | EXC1 / ALT2 |
| Undo (journal) | **403** | allowed | EXC2 / UC-02 |
| Consume / undo (API) | **403** | allowed | EXC3 |

**Split justification:** UC-06 mixes UI and one API-level exception (EXC3) on purpose: FR-10 is stated in terms of HTTP 403, and a clerk can reach the API with his own key, so the server-side check must be shown independently of what the UI hides.
