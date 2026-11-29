# 00 — Test basis: system, scope, requirements, rules and roles

| Item | Value |
|---|---|
| Course | SE3002 Software Quality Engineering — Final Project (Section B) |
| Group | 23I-0053 (Member 1) · 24P-3039 (Member 2) · 24I-3061 (Member 3) |
| MIS | **Grocy** — web-based ERP for household/small-shop inventory |
| Upstream | https://github.com/grocy/grocy |
| Licence | MIT (see `LICENSE.md`) |
| Baseline commit | `146f73af47fe65f806b6eea0ac5f3bee7cb62cb5` (2026-11-13, Grocy 4.7.1) — first commit of this repository |
| Stack | PHP 8.5 (Slim 4, LessQL), SQLite, Blade views, jQuery/Bootstrap front end |
| Module under test | **Stock** (`services/StockService.php`, `controllers/Api/StockApiController.php`, `controllers/StockController.php`, `views/purchase.blade.php`, `views/consume.blade.php`, `views/stockjournal.blade.php`) |

Grocy satisfies the selection criteria: browser UI, an HTTP REST API (documented in
`grocy.openapi.json`), persistent storage (SQLite file per data folder) and testable source.

## 1. The two related workflows

| | W1 — Purchase (receive stock) | W2 — Consume (remove stock) |
|---|---|---|
| UI | `/purchase` | `/consume` |
| API | `POST /api/stock/products/{productId}/add` | `POST /api/stock/products/{productId}/consume` |
| Starting condition | Product exists and is active; user has `STOCK_PURCHASE`; e.g. *SQE Keyboard* has stock 0 | Product has stock > 0; user has `STOCK_CONSUME`; e.g. *SQE Keyboard* has stock 10 |
| User action | Enter product, amount, (due date, price, location) and submit | Enter product, amount, (location, spoiled, specific entry) and submit |
| Expected outcome | New `stock` entry + `stock_log` booking of type `purchase`; product stock rises by the amount; confirmation toast "Added … to stock" | Stock entries reduced first-due-first-out; `stock_log` booking of type `consume`; product stock falls; amount larger than stock is rejected and stock is unchanged |

Undo (`/stockjournal`, `POST /api/stock/bookings/{bookingId}/undo`,
`POST /api/stock/transactions/{transactionId}/undo`) reverses a booking of either workflow and is
treated as part of both workflows.

**Shared record.** The product's stock — the `stock` rows of the product (amount per `stock_id`,
location, due date, open flag) and the `stock_log` bookings that produced them. W1 **creates**
stock rows and purchase bookings; W2 **reads** the same rows (available amount, FIFO order) and
**changes** them (reduces/deletes rows, writes consume bookings). The aggregate is exposed as
`stock_amount` by `GET /api/stock/products/{productId}`.

Worked example (mirrors the brief's illustration): start with 0 *SQE Keyboard*; purchase 10 → stock 10;
consume 4 → stock 6; try to consume 7 → rejected with
"Amount to be consumed cannot be > current unopened stock amount …", stock still 6.

## 2. Functional requirements

| ID | Workflow | Requirement | Source |
|---|---|---|---|
| FR-01 | W1 | An authorised user can purchase an active product with amount, optional due date, price and location; the system stores a stock entry and a `purchase` booking and returns the booking(s). | API doc `grocy.openapi.json` (`/stock/products/{productId}/add`), `StockService::AddProduct` |
| FR-02 | W1 | When no due date is supplied, the system derives the default due date from the product (and the freezer rule, BR-02). | `StockService::AddProduct` lines 157–178 |
| FR-03 | W1 | A purchase for a missing/inactive product or a non-positive amount is rejected with an error message and no stock change. | `StockService::AddProduct` lines 114–123 |
| FR-04 | W1 | For tare-weight products the entered amount is the gross weight; the stored amount is gross − tare − current stock (BR-03). | `StockService::AddProduct` lines 125–143, Grocy docs (tare weight handling) |
| FR-05 | W2 | An authorised user can consume an amount of a product; stock entries are used first-due-first-out (opened first) and a `consume` booking is written. | API doc `/stock/products/{productId}/consume`, `StockService::ConsumeProduct` |
| FR-06 | W2 | A consume larger than the available stock (total, or at the given location) is rejected and stock is unchanged. | `StockService::ConsumeProduct` lines 415–421 |
| FR-07 | W2 | A consume can be flagged as spoiled; the booking stores the flag. | API doc (`spoiled`), `ConsumeProduct` |
| FR-08 | W2 | A consume can be restricted to a location or to one specific stock entry (`stock_entry_id`). | API doc (`location_id`, `stock_entry_id`) |
| FR-09 | W1+W2 | A booking (or a whole transaction) can be undone once, reverting its stock effect (BR-04). | `StockService::UndoBooking`, API doc `/stock/bookings/{bookingId}/undo` |
| FR-10 | W1+W2 | Purchase needs permission `STOCK_PURCHASE`, consume needs `STOCK_CONSUME`; a request without it gets HTTP 403 and changes nothing. | `StockApiController` (`User::CheckPermission`), `permission_hierarchy` table |
| FR-11 | W1+W2 | The current stock of a product (shared record) can be read through the API and the stock overview page. | API doc `/stock/products/{productId}`, `/stockoverview` |

W1: FR-01…FR-04 (+FR-09…FR-11). W2: FR-05…FR-08 (+FR-09…FR-11). ≥ 3 per workflow.

## 3. Business rules

| ID | Type (brief) | Rule | Code |
|---|---|---|---|
| BR-01 | **Boundary / limit** | The amount of a purchase or consume must be **> 0**; a consume amount must be **≤ the available stock** (of the product, or at the given location). Limits: 0 and the current stock. | `AddProduct` L120, `ConsumeProduct` L372, L417 |
| BR-02 | **Decision (≥ 2 Boolean conditions)** | Default due date when none is given: IF freezing feature enabled **AND** a location is given **AND** that location is a freezer **AND** product `default_best_before_days_after_freezing ≥ −1` THEN due = today + freezing days (−1 ⇒ never = 2999-12-31); ELSE IF `default_best_before_days = −1` ⇒ never; ELSE IF `> 0` ⇒ today + days; ELSE today. | `AddProduct` L145–178 |
| BR-03 | **Decision (≥ 2 conditions)** | Tare weight: IF the product has tare handling enabled THEN (purchase) the gross amount must be **> tare + current stock**, (consume) the gross amount must be **≥ tare**; the posted amount is derived from the gross. Exact-amount flags (`addExactAmount`, `consumeExactAmount`) change how the gross is computed. | `AddProduct` L128–143, `ConsumeProduct` L386–399 |
| BR-04 | **Change of state** | Every booking is in state **Active** (`undone = 0`) or **Undone** (`undone = 1`). Allowed: Active → Undone via undo. Disallowed: Undone → anything ("Booking does not exist or was already undone"); undo of an Active booking that has later dependent bookings on the same stock entry ("Booking has subsequent dependent bookings, undo not possible"). | `UndoBooking` L1485–1510 |

## 4. User roles (test accounts, synthetic)

| Role | Test user | Grocy permissions | Allowed | Denied |
|---|---|---|---|---|
| Inventory Manager | `manager` / `Manager#2026` | `STOCK` (inherits PURCHASE, CONSUME, INVENTORY, TRANSFER, OPEN, EDIT) | purchase, consume, undo, view stock | user administration |
| Purchasing Clerk | `clerk` / `Clerk#2026` | `STOCK_PURCHASE` only | purchase, view stock | consume, undo (`STOCK_EDIT`), master data |

`admin` / `admin` (ADMIN) is used only by the seed script. API keys for each user are fixed test
values in `tests/team/scripts/seed_data.json`.

## 5. Test data (synthetic)

Created by `tests/team/scripts/grocyctl.py up <name> <port>` from `seed_data.json`:

| Key | Product (id) | Purpose |
|---|---|---|
| keyboard | SQE Keyboard (1) | stock 0 at start — the shared record of the worked example |
| mouse | SQE Mouse (2) | stock 5 at start (consume boundaries) |
| milk | SQE Milk (3) | due-date defaults (7 days; 30 after freezing) — BR-02 |
| icecream | SQE Ice Cream (4) | freezer location, never expires after freezing (−1) — BR-02 |
| flour | SQE Flour Jar (5) | tare weight 200 g, net stock 1000 g — BR-03 |
| discontinued | SQE Discontinued (6) | inactive product — invalid class |

Locations: Fridge (2), Warehouse (3), Pantry (4), Freezer (5, `is_freezer=1`). Quantity units: Piece (2), Pack (3), Gram (4).

## 6. Expected behaviour sources and assumptions

Expected results come from `grocy.openapi.json`, the in-app help texts, and the code paths named
above. Where the documentation is silent we record a justified assumption:

* **A-01** Repeating an identical purchase request creates a second booking (Grocy has no
  idempotency key). We treat duplicate creation on *retries of the same request* as an endpoint
  weakness, not as correct behaviour.
* **A-02** Undo of a purchase whose stock entry was already partly consumed should be refused
  (otherwise stock and journal disagree). Upstream code only counts later bookings that have a
  `correlation_id`; we test this as a suspected defect.
* **A-03** Error responses should not reveal server internals (stack traces, absolute paths).

## 7. Out of scope

Recipes, shopping lists, chores, batteries, tasks, equipment, calendar, barcode lookup plugins,
LDAP/reverse-proxy auth, and Grocy's other stock actions (inventory, transfer, open) except where
W1/W2 call them. Grocy has no upstream test suite; all tests are ours under `tests/team/`.
