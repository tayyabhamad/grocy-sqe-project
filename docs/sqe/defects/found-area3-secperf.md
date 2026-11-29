# Defects found by Area 3b (defensive security, performance and recovery)

Owner: Member 3 (24I-3061). System under test: Grocy 4.7.1 (baseline commit `146f73a`), `MODE=production`,
instances `sec` (127.0.0.1:18084) and `perf` (127.0.0.1:18085), synthetic seed data. All defects were
reproduced on 2026-11-29 by automated tests; evidence paths are relative to `docs/sqe/evidence/area3/`.

Severity: S1 critical … S4 minor. Priority: P1 fix now … P3 later. Risks refer to the risk register
categories used in the area reports (R-SEC-* security, R-INT-* data integrity, R-REL-* reliability).

| ID | Title | Sev | Prio | Category | Linked |
|---|---|---|---|---|---|
| D-PERF-01 | Stock bookings are not atomic: a storage failure mid-purchase/consume leaves an orphan booking and the retry duplicates it | S2 | P1 | Reliability / data integrity | FR-01, FR-05, FR-09, BR-04, A-01 |
| D-SEC-03 | Undoing one purchase deletes stock that belongs to other purchases (after automatic stock-entry compaction) | S2 | P1 | Data integrity (CIA: integrity) | FR-09, BR-04, FR-11 |
| D-SEC-01 | API error responses disclose stack trace, absolute server paths and line numbers in production mode | S3 | P2 | Information disclosure (CWE-209) | A-03, FR-10 |
| D-SEC-02 | UI workflow pages perform no server-side permission check (e.g. `/consume` served to a user without `STOCK_CONSUME`) | S4 | P3 | Broken access control, defence in depth (CWE-862) | FR-10, roles table |
| D-SEC-04 | No HTTP security headers (X-Content-Type-Options, X-Frame-Options/CSP, Referrer-Policy); `X-Powered-By` reveals PHP version | S4 | P3 | Security misconfiguration (CWE-693, CWE-1021, CWE-200) | A-03 |
| D-SEC-05 | API keys accepted in the URL query string and stored in plain text in `api_keys` | S4 | P3 | Credential handling (CWE-598, CWE-312) | FR-10 |
| D-SEC-06 | Session hardening gaps: no `Secure` flag option, 180-day remember-me token, no login throttling, logout via GET | S4 | P3 | Session management (CWE-614, CWE-307) | — |
| D-SEC-07 | Unknown or mistyped API routes answer HTTP 200 with an empty body instead of 404 | S4 | P3 | Error handling / API robustness (CWE-394) | FR-01, FR-05 (client cannot detect a no-op) |

Observation (no defect, not reachable): **DEP-01** front-end dependency `moment` 2.30.1 has advisory
GHSA-4p3w-j4w9-5jqw / CVE-2026-17495 (moderate; server-side `moment.locale()` path traversal) — upgrade to
≥ 2.31.0 (`security/audit/summary.md`, `security/audit/yarn-audit.json`).

---

## D-PERF-01 — Stock bookings are not atomic: a storage failure mid-purchase/consume leaves an orphan booking and the retry duplicates it

| Field | Value |
|---|---|
| Severity / Priority | **S2** (journal and stock of the shared record disagree; no crash, stock amount itself stays right) / **P1** |
| Category | Reliability (recoverability) / data integrity |
| Linked | FR-01, FR-05, FR-09, BR-04, assumption A-01; risk R-REL-01 (partial writes on storage failure) |
| Tests | `tests/team/performance/recovery/test_storage_failure_recovery.py`: `test_w1_purchase_storage_failure_is_atomic_and_retry_is_clean` and `test_w2_consume_…` (xfail strict, correct expectation), `test_w1_…_observed_behaviour`, `test_w2_…_observed_behaviour` (pass, pin today's behaviour) |
| Evidence | `performance/recovery/pytest-output.txt` (3 passed, 2 xfailed), `junit.xml`, `runxfail-detail.txt` (the failing assertion of the expected-behaviour tests), `w1_observed_run.json`, `w2_observed_run.json`, `w1_observed_cleanup.json` |

**Steps (W1)** 1. Reset `perf`; *SQE Keyboard* (id 1) has stock 0, no `stock`/`stock_log` rows.
2. Make the storage dependency fail for `stock` writes (test double: SQLite trigger `BEFORE INSERT ON stock … RAISE(ABORT, 'SQE fault injection: storage unavailable')`).
3. `POST /api/stock/products/1/add {"amount":3,"price":4.5}` as manager. 4. Inspect DB. 5. Drop the trigger, send the identical request again. 6. Inspect DB.

**Expected** Step 3 is rejected and leaves no trace (atomic); after the retry: stock 3, one `stock` row, exactly **one** active purchase booking; journal total = stock.

**Actual** Step 3 returns HTTP 400 `SQLSTATE[23000]: Integrity constraint violation: 19 SQE fault injection: storage unavailable`, stock stays 0, **but a purchase booking of 3 is already committed in `stock_log`** (its `stock_id` has no `stock` row = orphan). After the retry the stock is 3 (correct) but the journal holds **two** active purchases of 3 (journal net 6 vs stock 3). W2 is the same: consume 2 of 5 under a `stock` update/delete fault → HTTP 400, stock stays 5, a consume booking −2 is committed; after the retry stock 3 but the journal shows −4 (net 1 vs stock 3). Manual clean-up is possible: undoing the orphan booking (STOCK_EDIT) removes nothing from stock and makes journal and stock agree again (`w1_observed_cleanup.json`).

**Root cause** `StockService::AddProduct()` (lines 249–276: `$logRow->save()` L263, `$stockRow->save()` L276; per-unit branch L196–223) and `ConsumeProduct()` (`$logRow->save()` L467 → `$stockEntry->delete()` L469; L503 → `$stockEntry->update()` L505) write the `stock_log` row and then the `stock` row as separate auto-committed statements (`$logRow->save()`, `$stockRow->save()` / `$stockEntry->update()`); no `beginTransaction()`/`commit()` surrounds a booking (only `CompactStockEntries`/`MergeProducts` use transactions). Any failure between the two statements (disk full, I/O error, lock timeout, constraint, PHP fatal/timeout) leaves a partial write; the client sees an error and naturally retries (A-01: no idempotency key) → duplicate journal entries.

**Fix** Wrap each booking (all `stock_log` + `stock` writes of one transaction id, including `CompactStockEntries`) in one DB transaction (`GetDbConnectionRaw()->beginTransaction()` … `commit()`, `rollBack()` in `catch`), or move the write into a single SQL trigger. Optionally accept an idempotency key (`transaction_id`) so a retried request is recognised.

---

## D-SEC-03 — Undoing one purchase deletes stock that belongs to other purchases

| Field | Value |
|---|---|
| Severity / Priority | **S2** (silent loss of stock recorded by another user's booking; journal and stock disagree) / **P1** |
| Category | Data integrity (found while building the access matrix) |
| Linked | FR-09, FR-11, BR-04; risk R-INT-01 (shared record corrupted by undo). Related to, but different from, D-A1-01 (that one: undo after a partial consume) |
| Test | `tests/team/security/controls.spec.ts` › `SC-10` (test.fail with D-SEC-03) |
| Evidence | `security/controls/raw/SC-10.json`, `security/controls/results.md`; first seen in the access-matrix run (keyboard stock 3 → 0 after undoing one booking of 1) |

**Steps** 1. Clerk: `POST /api/stock/products/1/add {"amount":1,"price":2.25,"best_before_date":"2999-12-31","note":"SC-10 merge probe"}` (booking A).
2. Manager: the identical request (booking B). Stock +2. 3. Manager: `POST /api/stock/bookings/{B}/undo`.

**Expected** Only B is reverted: stock −1; A stays active and backed by stock.

**Actual** Undo returns 204 and the stock drops by **2** (back to the starting value); booking A is still `undone=0` but no stock row exists for it any more.

**Root cause** After each purchase `StockService::CompactStockEntries()` (line 1780) merges stock rows with identical attributes into one row and rewrites `stock_id` of all their bookings to one shared id. `UndoBooking()` (line 1485) then deletes *all* `stock` rows with that `stock_id` (`$this->DB->stock()->where('stock_id', $logRow->stock_id)->delete()`), and its "subsequent dependent bookings" check only looks at later bookings, so the earlier purchase A is not protected.

**Fix** In `UndoBooking()` for purchases, subtract the booking's amount from the merged row (delete only when it reaches 0) and refuse the undo if the remaining amount would become negative; or stop compacting rows that belong to different bookings.

---

## D-SEC-01 — API error responses disclose stack trace, absolute server paths and line numbers in production mode

| Field | Value |
|---|---|
| Severity / Priority | **S3** (information disclosure that helps an attacker map the server; no direct data loss) / **P2** |
| Category | Security — information exposure through error messages (CWE-209, OWASP A05:2021 Security Misconfiguration) |
| Linked | Assumption A-03 (confirmed), FR-10; risk R-SEC-03 |
| Tests | `controls.spec.ts` › `SC-03` (403), `SC-04` (404) — test.fail with D-SEC-01; also visible in access-matrix rows AC-10, AC-13, AC-18, AC-19 |
| Evidence | `security/controls/raw/SC-03.json`, `SC-04.json`, `security/access-matrix/raw/AC-10.json`, ZAP alert list `security/zap/alerts-table.md` |

**Steps** As clerk (`STOCK_PURCHASE` only): `POST /api/stock/products/2/consume {"amount":1}` with the clerk API key.

**Expected** `403 {"error_message":"Permission missing: STOCK_CONSUME"}` only (A-03).

**Actual** 403 with `error_details.stack_trace` (full PHP call stack), `error_details.file` = absolute Windows path of `PermissionMissingException.php` and `line`. Same for any API exception (unknown route 404, bad content type 400). Business errors additionally expose raw `SQLSTATE[…]` texts (seen in the recovery test).

**Root cause** `app.php` line 121: `$app->addErrorMiddleware(true, false, false)` hard-codes `displayErrorDetails = true` regardless of `GROCY_MODE`; `ExceptionController::__invoke` copies trace/file/line into the JSON body whenever that flag is set.

**Fix** `addErrorMiddleware(GROCY_MODE === 'dev', true, true)` (log details server-side instead), and map PDO exceptions to a generic message.

---

## D-SEC-02 — UI workflow pages perform no server-side permission check

| Field | Value |
|---|---|
| Severity / Priority | **S4** (the state change itself is still blocked by the API check; the page only exposes data the user can read anyway) / **P3** |
| Category | Broken access control — missing authorisation on UI routes (CWE-862, OWASP A01:2021), defence in depth |
| Linked | FR-10, roles table in `00-test-basis.md` (clerk: consume denied); risk R-SEC-01 |
| Test | `access-matrix.spec.ts` › `AC-12` (test.fail with D-SEC-02); contrast `AC-11` (submit blocked by API 403) and `AC-16/17` (`/users` *is* checked) |
| Evidence | `security/access-matrix/results.md`, `raw/AC-12.json`, `screenshots/AC-12.png` |

**Steps** Log in as clerk, open `/consume`.

**Expected** HTTP 403 (as `/users` does for a role without `USERS_READ`).

**Actual** HTTP 200, full consume form; only the sidebar entry is greyed out by client-side JS (`grocy.js` adds `disabled not-allowed` to `.permission-STOCK_CONSUME`). Submitting is rejected by the API (403) with a misleading toast "Error while saving, probably this item already exists".

**Root cause** `StockController::Consume()` (and `Purchase()`, `Inventory()`, `Transfer()`, `Journal()`) render without `User::CheckPermission`; permissions are enforced only in the API controllers.

**Fix** Call `User::CheckPermission($request, User::PERMISSION_STOCK_CONSUME)` (etc.) at the start of each page action, and show a "permission missing" message for 403 API responses in the front end.

---

## D-SEC-04 — Missing HTTP security headers; `X-Powered-By` reveals the PHP version

| Field | Value |
|---|---|
| Severity / Priority | **S4** / **P3** |
| Category | Security misconfiguration (CWE-693, CWE-1021 clickjacking, CWE-200 fingerprinting) |
| Linked | A-03; risk R-SEC-04 |
| Test | `controls.spec.ts` › `SC-06` (test.fail); ZAP passive alerts (see `security/zap/alerts-table.md`) |
| Evidence | `security/controls/raw/SC-06.json`, `security/zap/alerts.json` |

**Steps** `GET /login` and `GET /api/stock/products/1`; read the response headers.

**Expected** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` or CSP `frame-ancestors`, a Content-Security-Policy, `Referrer-Policy`; no `X-Powered-By`.

**Actual** none of these headers; `X-Powered-By: PHP/8.5.13`; API answers `Access-Control-Allow-Origin: *`.

**Root cause** Grocy adds no header middleware; `expose_php` is on in the PHP configuration; `CorsMiddleware` always sets `*`.

**Fix** Add a small Slim middleware (or reverse-proxy config) that sets the headers; `expose_php = Off`; restrict CORS to configured origins.

---

## D-SEC-05 — API keys accepted in the URL query string and stored in plain text

| Field | Value |
|---|---|
| Severity / Priority | **S4** / **P3** |
| Category | Credential handling (CWE-598 sensitive data in query string, CWE-312 cleartext storage) |
| Linked | FR-10; risk R-SEC-02 |
| Test | `controls.spec.ts` › `SC-09` (test.fail); `tests/team/security/controls/storage_and_source_check.py` |
| Evidence | `security/controls/raw/SC-09.json`, `security/controls/storage-check.json` (`stored_as_plaintext: true` for all keys), `security/controls/source-probes.md` |

**Steps** `GET /api/stock/products/1?GROCY-API-KEY=<clerk key>` without header; inspect `api_keys` (read-only).

**Expected** Key only accepted in the header; keys stored as a hash like session tokens are.

**Actual** HTTP 200; keys are compared and stored in plain text (`ApiKeyService::IsValidApiKey`, `where('api_key = :1 …')`). Keys in URLs end up in browser history, proxy/web-server logs and `Referer` headers; a copy of `grocy.db` (e.g. a backup) reveals every key, whereas session tokens are stored as SHA-256 hashes.

**Root cause** Deliberate upstream convenience (`ApiKeyAuthMiddleware`: "Not recommended, but it's also possible…").

**Fix** Config switch to disable query-string keys (default off); store `hash('sha256', key)` and compare hashes.

---

## D-SEC-06 — Session hardening gaps

| Field | Value |
|---|---|
| Severity / Priority | **S4** / **P3** |
| Category | Session management / authentication (CWE-614, CWE-307, CWE-352 for logout) |
| Linked | risk R-SEC-05 |
| Test | `controls.spec.ts` › `SC-01` (pass: HttpOnly, SameSite=Lax, session cookie), `SC-02` (test.fail) |
| Evidence | `security/controls/raw/SC-01.json`, `SC-02.json`, `security/controls/source-probes.md` |

**Actual** Cookies are `HttpOnly; SameSite=Lax` (good) but never `Secure`, even when Grocy is served over HTTPS; the server-side access session lives 10 days and the remember-me token 180 days (`SessionService`); `/login` has no throttling or lockout (source review — not tested actively); `/logout` is a GET route (logout CSRF).

**Fix** Set `secure => true` when the request is HTTPS (or by config); shorter remember-me lifetime with rotation; rate-limit failed logins per user/IP; make logout a POST.

---

## D-SEC-07 — Unknown or mistyped API routes answer HTTP 200 with an empty body

| Field | Value |
|---|---|
| Severity / Priority | **S4** (silent no-op; no data change) / **P3** |
| Category | Error handling / API robustness (CWE-394 unexpected status code) |
| Linked | FR-01, FR-05 (a client integrating W1/W2 cannot detect that its call did nothing); risk R-SEC-06 |
| Test | `controls.spec.ts` › `SC-04` (test.fail with D-SEC-07) |
| Evidence | `security/controls/raw/SC-04.json`, `security/controls/results.md` |

**Steps** `GET /api/stock/does-not-exist`; `POST /api/stock/products/1/purchase {"amount":1}` (typo for `…/add`), both with a valid key.

**Expected** HTTP 404 with a JSON `error_message`.

**Actual** HTTP 200, `Content-Type: text/html`, empty body, for both; nothing is booked (keyboard stock unchanged). A client (or a script) believes the purchase succeeded.

**Root cause** `routes.php` lines 273–277 register the CORS-preflight catch-all with `$app->any('/api/{routes:.+}', …)`, so every method on any unknown `/api/...` path matches it and returns the empty response.

**Fix** Register the catch-all for `OPTIONS` only (`$app->options(...)`), so other methods fall through to Slim's 404 handler.

