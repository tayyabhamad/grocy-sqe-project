# Area 3b — Defensive security assessment (Member 3, 24I-3061)

Scope: our own local copy of Grocy 4.7.1 (baseline commit `146f73a`), instance `sec` on
`http://127.0.0.1:18084`, synthetic seed data only (`tests/team/scripts/seed_data.json`), `MODE=production`.
Method: passive inspection, source/config review and normal application actions by the two test roles.
**No active attacks** (no active scan, spider, fuzzing, brute force or attack payloads).

Evidence root: `docs/sqe/evidence/area3/security/` (abbreviated `EV/` below). Defects: `docs/sqe/defects/found-area3-secperf.md`.

## 1. Attack surface of W1 (Purchase) and W2 (Consume)

### 1.1 Entry points

Authentication: every route except `/` and `/login` goes through `DefaultAuthMiddleware`
(`middleware/Auth/BaseAuthMiddleware.php`). UI routes accept only the session cookie
`grocy_session_access_token` (or the remember-me cookie); `/api/*` routes accept the session cookie **or** an
API key (header `GROCY-API-KEY`, or the same name as a URL query parameter). Authorisation is a per-handler call
`User::CheckPermission($request, <PERMISSION>)` that resolves the user's permissions through the
`user_permissions_resolved` view (`permission_hierarchy`: `STOCK` ⇒ `STOCK_PURCHASE`, `STOCK_CONSUME`, `STOCK_EDIT`, …).

| # | Entry point | Workflow | Auth | Server-side permission check | Data read / written |
|---|---|---|---|---|---|
| E1 | `GET/POST /login`, `GET /logout` | both (entry) | public / session | — | `users.password` (Argon2id verify), `sessions` (insert/delete SHA-256 token hash) |
| E2 | `GET /purchase` (UI page) | W1 | session | **none** (page renders for any logged-in user) | reads `products`, `locations`, `quantity_units`, `shopping_locations`, `product_barcodes` |
| E3 | `GET /consume` (UI page) | W2 | session | **none** (D-SEC-02) | reads `products` with stock, `stock_current`, `locations`, `recipes` |
| E4 | `GET /stockjournal`, `/stockoverview`, `/stockentries` | both | session | none (read-only) | `stock_log` (via `uihelper_stock_journal`), `stock`, `users` (display names) |
| E5 | `POST /api/stock/products/{id}/add` (+ `/by-barcode/{barcode}/add`) | W1 | cookie or API key | `STOCK_PURCHASE` | **writes** `stock_log` (insert), `stock` (insert), then `CompactStockEntries` rewrites `stock.stock_id` / `stock_log.stock_id` and deletes merged `stock` rows |
| E6 | `POST /api/stock/products/{id}/consume` (+ by-barcode) | W2 | cookie or API key | `STOCK_CONSUME` | **writes** `stock_log` (insert), `stock` (update/delete) |
| E7 | `GET /api/stock/products/{id}` (+ `/entries`, `/locations`, `/price-history`) | both | cookie or API key | none (any authenticated user) | reads `products`, `stock`, `stock_log`, prices, locations |
| E8 | `POST /api/stock/bookings/{id}/undo`, `POST /api/stock/transactions/{id}/undo` | both | cookie or API key | `STOCK_EDIT` | **writes** `stock_log.undone`, deletes/inserts `stock` rows |
| E9 | `GET /api/stock/bookings/{id}`, `/transactions/{id}`, `GET /api/objects/stock_log`, `/objects/stock` | both | cookie or API key | none (read) | `stock_log`, `stock` |
| E10 | `GET /api/objects/api_keys`, `/objects/sessions` | — | cookie or API key | entity marked *NoListing* → refused (400) | `api_keys`, `sessions` |
| E11 | `/users`, `/api/users*`, `/api/users/{id}/permissions` | admin | cookie or API key | `USERS_READ` / `USERS_CREATE` / `USERS_EDIT` / `ADMIN` | `users`, `user_permissions` |

### 1.2 Data stores involved

| Table | Content (security relevance) | Observed protection (EV/controls/storage-check.json) |
|---|---|---|
| `stock` | current stock entries (amount, `stock_id`, location, price, due date) — the shared record | written only via E5/E6/E8; no DB-level constraints against negative/orphan states |
| `stock_log` | booking journal (purchase/consume, `undone`, `user_id`, `transaction_id`) | not editable/deletable through the generic API (`ExposedEntityNoEdit/NoDelete`) |
| `products` | master data incl. tare/due-date rules (BR-02/03) | edit needs `MASTER_DATA_EDIT` |
| `api_keys` | API keys per user, expiry, `last_used` | **stored in plain text** (all 3 keys, `stored_as_plaintext=true`); not listable via API |
| `sessions` | session/remember-me tokens | only the **SHA-256 hash** of the 256-bit random token is stored (64 hex chars) |
| `users` | user names, password hashes | **Argon2id** (`$argon2id$`, `PASSWORD_ARGON2ID`, rehash on login) |
| `user_permissions` | user ↔ permission (manager: `STOCK`; clerk: `STOCK_PURCHASE`) | edit needs `ADMIN` |

## 2. Access matrix and automated access checks (Playwright)

### 2.1 Intended matrix (from the roles table in `00-test-basis.md` and the permission hierarchy)

| Action | Channel | anonymous | clerk (`STOCK_PURCHASE`) | manager (`STOCK`) | Checks |
|---|---|---|---|---|---|
| View purchase page | UI | Denied (→ login) | Allowed | Allowed | AC-01, AC-04, AC-03 |
| Purchase (W1) | UI form | — | Allowed | Allowed | AC-05 |
| Purchase (W1) | API | Denied (401) | Allowed | Allowed | AC-02*, AC-06, AC-07 |
| View consume page | UI | Denied | **Denied** | Allowed | AC-12 |
| Consume (W2) | UI form | — | **Denied** | Allowed | AC-11, AC-08 |
| Consume (W2) | API | Denied | **Denied** (403) | Allowed | AC-10, AC-09 |
| Undo booking (`STOCK_EDIT`) | API | Denied | **Denied** (403) | Allowed | AC-13, AC-14 |
| View stock journal | UI | Denied | Allowed (read) | Allowed | AC-15 |
| User administration | UI / API | Denied | **Denied** | **Denied** (no `USERS_*`) | AC-16, AC-17, AC-18, AC-19 |
| Read API keys / sessions | API | Denied | **Denied** | Denied | AC-20 |

\* AC-02 checks the anonymous read of the shared record (`GET /api/stock/products/1`).

### 2.2 Automated verification

`tests/team/security/access-matrix.spec.ts` (config `tests/team/security/playwright.config.ts`, project
`access-matrix`, 1 worker, instance reset by `global-setup.ts`). Every check performs a normal action as
the role (UI login through the real form, product picked by typing like a user, or an API call with the
role's synthetic key), writes role / action / expected / observed / evidence (status, body excerpt,
screenshot) to `EV/access-matrix/raw/<ID>.json` **before** asserting, and `global-teardown.ts` generates
`EV/access-matrix/results.md` and `results.json` (never edited by hand). State-changing checks compare the
stock before/after through the API (and the `stock_log` row count for AC-10).

Command: `cd tests/team && npx playwright test -c security/playwright.config.ts --project=access-matrix`
(console: `EV/access-matrix/playwright-console.txt`; 29 tests incl. the controls checks, all green with the
known mismatches marked `test.fail()`).

**Result: 20 access decisions verified automatically across both roles and the anonymous visitor —
9 expected *Allowed*, 11 expected *Denied*; 19 match, 1 mismatch.**

| ID | Role | Action | Expected | Observed (evidence) | Verdict |
|---|---|---|---|---|---|
| AC-03/04 | manager / clerk | open `/purchase` | Allowed | 200, form visible (screenshots AC-03/04.png) | PASS |
| AC-05 | clerk | purchase 2 via UI form | Allowed | POST …/add 200, toast "Added 2 Pieces of SQE Keyboard to stock", stock 0 → 2 (AC-05.png) | PASS |
| AC-06/07 | clerk / manager | purchase 1 via API | Allowed | 200, stock +1 each | PASS |
| AC-08 | manager | consume 1 via UI form | Allowed | POST …/consume 200, toast "Removed 1 Piece of SQE Mouse", stock 5 → 4 (AC-08.png) | PASS |
| AC-09 | manager | consume 1 via API | Allowed | 200, stock 4 → 3 | PASS |
| **AC-10** | clerk | consume via API | **Denied** | **403 "Permission missing: STOCK_CONSUME"**, stock 3 → 3, `stock_log` rows 3 → 3 (body also carries a stack trace → D-SEC-01) | PASS |
| AC-11 | clerk | submit `/consume` form | Denied | POST …/consume **403**, stock unchanged; UI shows misleading "Error while saving, probably this item already exists" (AC-11.png) | PASS |
| **AC-12** | clerk | open `/consume` | **Denied** | **200, full form rendered**, menu item only greyed out client-side (AC-12.png) | **MISMATCH → D-SEC-02** |
| AC-13/14 | clerk / manager | undo a purchase booking | Denied / Allowed | 403 "Permission missing: STOCK_EDIT", stock unchanged / 204, `undone=1`, stock −1 | PASS |
| AC-15 | clerk | open `/stockjournal` | Allowed | 200, journal table | PASS |
| AC-16/17 | clerk / manager | open `/users` | Denied | 403 page (AC-16/17.png) | PASS |
| AC-18/19 | clerk / manager | `POST /api/users` / `GET /api/users` | Denied | 403, no user created | PASS |
| AC-20 | clerk | list `api_keys` / `sessions` | Denied | 400 "Entity does not exist or is not exposed", no key material | PASS |
| AC-01/02 | anonymous | `/purchase` / `GET /api/stock/products/1` | Denied | 302 → /login / 401 | PASS |

**Interpretation.** Authorisation of the state-changing operations of W1/W2 is enforced on the server, in
the API layer, for both channels (the UI form calls the same API with the session cookie) — no denied
action changed stock or journal. The weakness is defence in depth: UI pages themselves are not protected
(D-SEC-02), so the access decision relies entirely on every API handler calling `CheckPermission`.
While building AC-13/14 we also found that undoing one purchase can delete stock belonging to another
purchase after automatic stock-entry compaction (D-SEC-03, integrity; reproduced by SC-10).

## 3. OWASP ZAP passive scan during W1/W2

**Set-up.** `python -I tests/team/security/zap/run_zap_passive.py` starts ZAP 2.17.0 headless
(`java -jar zap-2.17.0.jar -daemon -silent -host 127.0.0.1 -port 8090 -config api.disablekey=true`, API bound to
127.0.0.1, own home dir), switches ZAP to **mode `safe`**, enables all passive rules (list in
`EV/zap/passive-rules.json`), resets `sec`, and runs Playwright project `zap-workflows`
(`tests/team/security/zap-workflows.spec.ts`) with `ZAP_PROXY=http://127.0.0.1:8090`. The config sets the
Chromium proxy with bypass list `<-loopback>` (Chromium otherwise never proxies 127.0.0.1). The workflows:
anonymous login page + one rejected login; **manager**: UI purchase 10 × SQE Keyboard (W1), UI consume 4 (W2),
journal, overview, logout; **clerk**: UI purchase 1 × SQE Mouse (W1), UI consume attempt (W2, rejected 403),
journal, `/users` (403), logout. After the run the script polls `pscan/view/recordsToScan` until 0 and exports
alerts via the API. **No spider and no active scan** (`active_scans_before/after = []` in `run-meta.json`).

**Run used (attempt 3, 2026-11-29 15:14–15:17):** Playwright 3/3 passed; ZAP saw **843 messages / 187 URLs**
for the target, including `POST /api/stock/products/1/add` (200), `…/1/consume` (200), `…/2/add` (200) and
`…/2/consume` (403) (`EV/zap/urls.json`, server log). Passive queue at export: 0.

| Risk | Alert (ZAP rule id) | Instances | CWE | Assessment |
|---|---|---|---|---|
| Medium | Content Security Policy header not set (10038) | 8 | 693 | **Valid** — no CSP on any HTML page → D-SEC-04 |
| Medium | Missing anti-clickjacking header (10020) | 6 | 1021 | **Valid** — no `X-Frame-Options`/`frame-ancestors` → D-SEC-04 |
| Medium | Cross-domain misconfiguration (10098) | 17 | 264 | **Valid, low impact** — API sends `Access-Control-Allow-Origin: *` (CorsMiddleware); without `Allow-Credentials` browsers do not send cookies cross-origin, so other sites cannot read cookie-authenticated data; still broader than needed → D-SEC-04 fix (restrict origins) |
| Medium | Absence of anti-CSRF tokens (10202) | 2 | 352 | **Valid for `/login` only** (login CSRF); W1/W2 forms post JSON via XHR, which SC-08 shows is gated → D-SEC-06 |
| Low | Server leaks information via `X-Powered-By` (10037) | 29 | 497 | **Valid** → D-SEC-04 |
| Low | X-Content-Type-Options header missing (10021) | 93 | 693 | **Valid** → D-SEC-04 |
| Info | Information disclosure – suspicious comments (10027) | 21 | 615 | False positive for our purpose: words like "TODO/user" inside minified vendor libraries (jQuery, bootbox, moment) |
| Info | Modern web application (10109), authentication request identified (10111), session management response identified (10112) | 5 / 2 / 1 | — | Informational: ZAP recognised the login form and the `grocy_session_*` cookies |

**Totals: 184 alert instances in 10 alert types — 0 High, 4 Medium types (33 instances), 2 Low types
(122), 4 Informational (29).** Raw: `EV/zap/alerts.json`, `alerts-summary.json`, grouped
`alerts-table.md`, HTML report `zap-passive-report.html`, ZAP log `zap-run.log`, Playwright output
`playwright-zap-workflows.txt`.

**What ZAP did not find.** The passive rule "Application Error Disclosure" did not flag the JSON stack
traces of D-SEC-01 (it targets HTML error pages), and passive scanning cannot see authorisation problems
(D-SEC-02) or business-logic integrity issues (D-SEC-03) — those came from our explicit checks. ZAP
confirms the header findings independently.

**Earlier attempts (kept, not used):** `EV/zap/attempt-1-incomplete/` (293 messages; the manager purchase
did not submit because the form was not yet valid under the slower proxied page — fixed by waiting for
form validity) and `EV/zap/attempt-2-partial/` (450 messages; both purchases were sent but the tests timed
out waiting for the success toast, so no consume traffic — fixed by asserting the booking response instead
of waiting for the toast). Both found the same 10 alert types.

## 4. Review of security controls (source + configuration + observed behaviour)

Automated checks: `tests/team/security/controls.spec.ts` (SC-01 … SC-10, same Playwright run) →
`EV/controls/results.md`; storage and source evidence: `tests/team/security/controls/storage_and_source_check.py`
→ `EV/controls/storage-check.json` (no secret values written) and `EV/controls/source-probes.md` (file:line of
every relevant statement).

| # | Control | Source / config evidence | Observed evidence | Verdict |
|---|---|---|---|---|
| C1 | **Server-side role checks** | `StockApiController`: `CheckPermission(STOCK_PURCHASE)` L87, `(STOCK_CONSUME)` L259, `(STOCK_EDIT)` L888/L903; `UsersController` checks `USERS_READ`; `StockController` (pages) has **0** `CheckPermission` calls; menu disabling only in `public/js/grocy.js` L868 | AC-01…AC-20: all denied API/state changes rejected (401/403), stock unchanged; `/consume` page served to clerk (AC-12) | **Effective for W1/W2 state changes; missing on UI pages → D-SEC-02** |
| C2 | **Error handling / information disclosure (A-03)** | `app.php` L121 `addErrorMiddleware(true, false, false)` (display details hard-coded on); `ExceptionController` adds `stack_trace`, `file`, `line` to every API error | SC-03: 403 body has 27-frame stack trace and `E:\…\controllers\Users\User.php` line 59; SC-08: 400 "Bad Content-Type" also carries a trace; SC-05: business-rule 400 is clean; recovery test: PDO errors return raw `SQLSTATE[23000]…` text | **Fails → D-SEC-01** |
| C3 | **Session cookie attributes / lifetime** | `BaseAuthMiddleware::SetSessionCookie`: `httponly=true`, `samesite=Lax`, `expires=0` (access), +180 days (remember-me), **no `secure`**; `SessionService`: server-side access session 10 days, remember-me 180 days, token = `bin2hex(random_bytes(32))`, only SHA-256 hash stored | SC-01: `HttpOnly=true, SameSite=Lax, Secure=false, expires=session`; SC-02: remember-me ≈ 180 days, `Secure=false`; `storage-check.json`: all session `token_hash` values are 64-hex SHA-256 | **Good basics; hardening gaps → D-SEC-06** |
| C4 | **CSRF protection on state-changing posts** | No anti-CSRF token anywhere in application code (`source-probes.md`: 0 files); API body accepted only with `Content-Type: application/json` (`BaseApiController` L160–163); cookies `SameSite=Lax`; CORS `Access-Control-Allow-Origin: *` without credentials | SC-08: POST …/add with valid session cookie but form-encoded body → **400**, stock unchanged; ZAP: "Absence of Anti-CSRF Tokens" on `/login` | **Mitigated for W1/W2 by JSON-only + SameSite=Lax (cross-site forms cannot send JSON with cookies); login form and GET `/logout` unprotected (D-SEC-06)**. Note: other services on `127.0.0.1` other ports count as *same-site*, so SameSite does not separate them. |
| C5 | **API-key handling** | keys = `bin2hex(random_bytes(24))` (192 bit); header `GROCY-API-KEY` **or** query parameter of the same name (`ApiKeyAuthMiddleware`); plain-text `where('api_key = :1 …')`; `api_keys`/`sessions` marked *NoListing* | SC-09: key in URL → 200; AC-20: listing refused; `storage-check.json`: `stored_as_plaintext: true` for all 3 keys | **Partially → D-SEC-05** |
| C6 | **Password hashing** | `UsersService`: `password_hash($password, PASSWORD_ARGON2ID)`; login `password_verify` + `password_needs_rehash` | `storage-check.json`: all 3 users `argon2id`, 97-char hashes; SC-07: wrong password and unknown user give the identical `302 → /login?invalid=true`, no cookie | **Good** (no user enumeration). No throttling/lockout (source review only, not tested actively) → D-SEC-06 |
| C7 | **Security headers / fingerprinting** | no header middleware; PHP `expose_php` on | SC-06: no `X-Content-Type-Options`, `X-Frame-Options`, CSP, `Referrer-Policy`; `X-Powered-By: PHP/8.5.13`; confirmed by ZAP (section 3) | **Fails → D-SEC-04** |
| C8 | **API surface robustness** | `routes.php` L273–277: CORS catch-all `$app->any('/api/{routes:.+}')` returns an empty response | SC-04: `GET /api/stock/does-not-exist` and `POST …/products/1/purchase` (typo) → **200, empty body**, nothing booked | **Fails → D-SEC-07** (a client cannot tell that its call did nothing) |

## 5. Open-source dependency audit

Script: `python -I tests/team/security/audit/run_dependency_audit.py` → `EV/audit/` (raw outputs + `summary.md`).

| Ecosystem | Tool (open source) | Verified set | Result |
|---|---|---|---|
| PHP | `composer audit --format=json` (installed, `packages/`) and `composer audit --locked` (Composer 2.11.3, Packagist/FriendsOfPHP advisory DB) | `composer show --format=json`: **114 packages** = 62 runtime + 52 `require-dev` test tooling (phpunit, infection); list in `EV/audit/composer-show.json` and `summary.md` | **0 advisories, 0 abandoned** (exit code 0 both modes) |
| PHP (cross-check) | OSV.dev `querybatch` API (open data) | 112 Packagist versions (2 VCS forks `gettext/gettext dev-4.x-fork 3cafd9f`, `morris/lessql dev-master-fork bab1170` have no release version and cannot be matched — listed as a limitation) | 0 matches |
| Front end | `npx yarn@1.22.22 audit --json --groups dependencies` | **48 packages** in `yarn.lock` (`EV/audit/yarn-lock-packages.json`; yarn counts 59 dependency nodes) | exit code 4 (= moderate): **1 advisory** reported via 3 paths |
| Front end (cross-check) | OSV.dev | 48 npm versions | 1 match (same advisory) |

**Finding DEP-01 — `moment` 2.30.1: GHSA-4p3w-j4w9-5jqw / CVE-2026-17495 (moderate, CVSS 5.9, CWE-27 path
traversal in `moment.locale()` with a crafted non-string locale name; fixed in 2.31.0).** Paths: `moment`
(direct), `chart.js>moment`, `tempusdominus-bootstrap-4>moment-timezone>moment`.
*Impact for Grocy:* low — the advisory affects server-side (Node.js) use where `moment.locale()` loads files;
Grocy runs moment only in the browser and calls `moment.locale()` only as a getter (`grocy.js` L715,
`datetimepicker.js` L94). Not exploitable in this deployment, but it is a known-vulnerable component (OWASP A06).
*Correction:* bump `moment` to `^2.31.0` in `package.json`, `yarn install`, re-run the audit. Tracked as an
observation in the defect log summary (no separate defect: no reachable impact).

OWASP Dependency-Check was **not run**: it first downloads the full NVD data set (hours without an API key
on this machine); the brief allowed skipping it if it does not finish in ~10 minutes. Composer audit, yarn
audit and OSV.dev cover both ecosystems with open advisory databases.

## 6. Findings summary (root cause, severity, risk, fix)

| ID | Finding | Sev / Prio | Risk (likelihood × impact) | Root cause | Fix |
|---|---|---|---|---|---|
| D-SEC-03 | Undo of one purchase deletes stock of other identical purchases | S2 / P1 | R-INT-01 — likely (identical purchases are common: same product, price, date) × high (silent stock loss, journal ≠ stock) | `CompactStockEntries` merges rows and rewrites `stock_id`; `UndoBooking` deletes all rows of that `stock_id` | subtract the booking amount instead of deleting the merged row; refuse if insufficient |
| D-SEC-01 | Stack traces + absolute paths in API errors (production) | S3 / P2 | R-SEC-03 — certain for any error × medium (reconnaissance aid) | `addErrorMiddleware(true, …)` hard-coded | details only in `dev` mode, log server-side; generic text for PDO errors |
| D-SEC-02 | UI pages without server-side permission checks | S4 / P3 | R-SEC-01 — possible × low (API still blocks the action) | checks only in API controllers | `CheckPermission` in page actions; clear 403 message in UI |
| D-SEC-04 | No security headers; `X-Powered-By` | S4 / P3 | R-SEC-04 — possible × low/medium (clickjacking, MIME sniffing, fingerprinting) | no header middleware, `expose_php=On` | header middleware or reverse-proxy config; `expose_php=Off` |
| D-SEC-05 | API key in URL accepted; keys stored in plain text | S4 / P3 | R-SEC-02 — possible × medium (key leak via logs/backups) | convenience design | disable query keys by default; store SHA-256 of keys |
| D-SEC-06 | No `Secure` option, 180-day remember-me, no login throttling, GET logout | S4 / P3 | R-SEC-05 — possible × medium | defaults chosen for LAN use | `secure` when HTTPS, shorter lifetime + rotation, rate limiting, POST logout |
| D-SEC-07 | Unknown API routes return empty 200 | S4 / P3 | R-SEC-06 — likely (typos, client bugs) × low (silent no-op) | CORS catch-all registered for every method | register the catch-all for `OPTIONS` only; 404 JSON otherwise |
| DEP-01 | `moment` 2.30.1 known vulnerability | observation | low (not reachable) | outdated dependency | upgrade to ≥ 2.31.0 |

Details (steps, expected, actual, evidence, linked FR/BR): `docs/sqe/defects/found-area3-secperf.md`.

## 7. How to reproduce everything

```bash
python -I tests/team/scripts/grocyctl.py up sec 18084                      # instance (port plan in 01-setup.md)
cd tests/team && npx playwright test -c security/playwright.config.ts --project=access-matrix && cd ../..
python -I tests/team/security/zap/run_zap_passive.py                        # ZAP passive + workflows
python -I tests/team/security/controls/storage_and_source_check.py          # storage + source probes
python -I tests/team/security/audit/run_dependency_audit.py                 # composer / yarn / OSV audit
```

Env vars (CI/Linux): `SEC_BASE_URL`, `SEC_INSTANCE`, `SEC_SKIP_RESET`, `SEC_EVIDENCE_DIR`, `ZAP_DIR`, `ZAP_PORT`,
`JAVA_BIN`, `PHP_BIN`, `COMPOSER_PHAR`, `NPX_BIN`, `PYTHON_BIN`.

## 8. Limitations

* Passive/defensive only: no active scan, no fuzzing, no brute force — e.g. login throttling, SQL injection
  or XSS were reviewed only where the code made it obvious (prepared statements via LessQL; HTMLPurifier on
  API input), not attacked.
* One machine, loopback, HTTP only (so the `Secure` flag could not be observed under HTTPS).
* ZAP saw only the traffic of our workflows (no spider), so pages outside W1/W2 were not analysed.
* Two VCS-fork PHP packages cannot be matched against advisory databases by version.
