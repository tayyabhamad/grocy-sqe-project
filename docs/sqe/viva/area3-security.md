# Viva guide — Area 3b Defensive security (Member 3, 24I-3061)

Full report: `docs/sqe/area3/security.md`. Evidence: `docs/sqe/evidence/area3/security/`.
Defects: `D-SEC-01 … D-SEC-07` in `docs/sqe/defects/found-area3-secperf.md`.

## 1. What each test / report shows

| Artefact | What it shows | Where |
|---|---|---|
| Attack-surface table | every UI route / API endpoint of W1 and W2, how it is authenticated, which permission is checked server-side, and which tables it reads/writes | `area3/security.md` §1 |
| Access matrix (intended) | role × action → Allowed/Denied, derived from the roles table and `permission_hierarchy` | §2.1 |
| `access-matrix.spec.ts` | 20 automated access decisions (9 allowed, 11 denied) for anonymous / clerk / manager, via UI and API; each writes expected/observed/evidence before asserting | `tests/team/security/` |
| `access-matrix/results.md` | generated table + raw JSON per check + screenshots | `evidence/area3/security/access-matrix/` |
| `controls.spec.ts` | 10 checks of security controls (cookies, error disclosure, headers, login messages, CSRF content-type gate, API key in URL, unknown routes, undo integrity) | `controls/results.md` |
| `storage_and_source_check.py` | password-hash scheme, key/token storage (no secrets written), file:line of each control in the source | `controls/storage-check.json`, `controls/source-probes.md` |
| `run_zap_passive.py` + `zap-workflows.spec.ts` | ZAP 2.17 headless proxy in **safe mode**, Playwright drives W1/W2 as both roles through it, passive queue drained, alerts exported (JSON + HTML) | `evidence/area3/security/zap/` |
| `run_dependency_audit.py` | composer audit, yarn audit, OSV.dev cross-check + exact package inventory | `evidence/area3/security/audit/` |

## 2. Commands to demo

```bash
python -I tests/team/scripts/grocyctl.py up sec 18084
cd tests/team && npx playwright test -c security/playwright.config.ts --project=access-matrix && cd ../..
python -I tests/team/security/zap/run_zap_passive.py
python -I tests/team/security/controls/storage_and_source_check.py
python -I tests/team/security/audit/run_dependency_audit.py
curl -s -X POST -H "GROCY-API-KEY: sqe-clerk-key-0000000000000000000000000000000000" -H "Content-Type: application/json" \
     -d '{"amount":1}' http://127.0.0.1:18084/api/stock/products/2/consume      # 403 + stack trace (D-SEC-01)
```

## 3. Key results (memorise)

* Access matrix: **20 decisions, 19 as expected, 1 mismatch** (AC-12: clerk can open `/consume`, D-SEC-02).
  Every denied state change (clerk consume via API/UI, clerk undo, user admin) returned 401/403 and left
  stock and journal unchanged.
* Controls: 10 checks, 4 meet expectation (SC-01 cookie basics, SC-05 business errors clean, SC-07 no user
  enumeration, SC-08 JSON-only gate blocks form CSRF); 6 document weaknesses (D-SEC-01/03/04/05/06/07).
* ZAP (attempt 3, 843 proxied messages, passive queue 0, no active scan): **184 alert instances in 10
  types — 0 High, 4 Medium** (CSP missing ×8, anti-clickjacking missing ×6, cross-domain/CORS `*` ×17,
  absence of anti-CSRF tokens ×2 on `/login`), **2 Low** (`X-Powered-By` ×29, X-Content-Type-Options
  missing ×93), 4 Informational. ZAP did *not* detect the JSON stack traces (D-SEC-01) — our explicit check did.
* Dependencies: 114 PHP packages → 0 advisories; 48 yarn.lock packages → 1 moderate (`moment` 2.30.1,
  CVE-2026-17495, not reachable in the browser; upgrade to 2.31.0).

## 4. How to explain the results

* **Defensive scope**: our own copy, synthetic data, normal requests only; ZAP passive in safe mode, no
  spider, `active_scans_after = []` in `zap/run-meta.json` proves no active scan ran.
* **Why the API is the real access boundary**: the UI forms call the same REST endpoints with the session
  cookie, and every stock-changing handler calls `User::CheckPermission`. The UI only greys out menu items
  in JavaScript, so page access is not a control (D-SEC-02) — but the action is still blocked (AC-11).
* **Why a mismatch test is still "green"**: known weaknesses are marked `test.fail()` with the defect id;
  Playwright fails the run if such a test unexpectedly passes, so a fix is noticed. The record is written
  before the assertion; the teardown flags any missing record so a test cannot "fail for the wrong reason" silently.
* **D-SEC-01**: `app.php` hard-codes `addErrorMiddleware(true, …)` → stack trace, absolute path and line
  number in every API error, even in `MODE=production` (confirms assumption A-03).
* **D-SEC-03** (integrity, found while testing undo): identical purchases are merged into one stock row;
  undoing the newest purchase deletes the whole merged row, so the other user's stock disappears.
* **CSRF**: no tokens, but the API accepts only `application/json` bodies (a cross-site HTML form cannot
  send that without a CORS preflight) and cookies are `SameSite=Lax`; SC-08 shows a form-encoded POST with a
  valid cookie is rejected (400) and stock is unchanged.

## 5. Likely questions and answers

1. **Q: What is the difference between authentication and authorisation here?** A: Authentication =
   `DefaultAuthMiddleware` (session cookie, or API key for `/api`); authorisation = `User::CheckPermission`
   in each handler against `user_permissions_resolved`. AC-01/02 test authentication, AC-03…AC-20 authorisation.
2. **Q: How did you choose expected results for the matrix?** A: From the roles table in `00-test-basis.md`
   (clerk: purchase + view stock; manager: purchase, consume, undo; nobody: user admin) and the permission
   hierarchy (`STOCK` includes `STOCK_EDIT`). FR-10 requires 403 and no change.
3. **Q: Why is AC-12 a defect if the clerk cannot actually consume?** A: Least privilege / OWASP A01: access
   control must be enforced server-side for every resource. `/users` does this; `/consume` doesn't. Impact is
   low because the API blocks the action — hence S4/P3, a defence-in-depth finding.
4. **Q: Why route Chromium through ZAP with `<-loopback>`?** A: Chromium never proxies 127.0.0.1 by default;
   the bypass rule `<-loopback>` removes that implicit exception so ZAP sees the traffic (verified by
   `messages_for_target` in `run-meta.json`).
5. **Q: Why passive and not active scan?** A: The brief is a defensive assessment; passive rules only analyse
   traffic our normal workflows generate, so nothing is attacked or modified. ZAP mode `safe` additionally
   blocks dangerous actions.
6. **Q: Which ZAP alerts matter most and are any false positives?** A: CSP / anti-clickjacking /
   X-Content-Type-Options missing are real (confirmed by SC-06). "Absence of anti-CSRF tokens" is real for the
   login form but W1/W2 use the JSON API, mitigated by JSON-only + SameSite. "Suspicious comments" and
   "Modern web application" are informational (comments in minified vendor libraries).
7. **Q: How are passwords stored?** A: Argon2id (`PASSWORD_ARGON2ID`, rehash on login); `storage-check.json`
   shows the `$argon2id$` prefix for all users. Session tokens: only SHA-256 hashes stored. API keys: plain text (D-SEC-05).
8. **Q: What cookie attributes did you verify and why?** A: `HttpOnly` (no JS access → limits XSS token
   theft), `SameSite=Lax` (no cookies on cross-site POST → CSRF), session expiry, `Secure` (missing: cookie
   would also go over HTTP → D-SEC-06). Verified with `context.cookies()` and in `BaseAuthMiddleware`.
9. **Q: What does the dependency audit prove and not prove?** A: That no *known, published* advisory matches
   the exact installed versions (composer audit, yarn audit, OSV). It does not prove absence of unknown
   vulnerabilities, and two VCS-fork packages cannot be matched by version.
10. **Q: Why not OWASP Dependency-Check?** A: It needs a full NVD download that takes far longer than the
    10-minute budget on this machine; composer/yarn audit + OSV cover both ecosystems with open databases.
11. **Q: Is the `moment` advisory exploitable in Grocy?** A: No reachable path: it affects server-side
    `moment.locale(<non-string>)` loading files in Node.js; Grocy uses moment in the browser and calls
    `moment.locale()` only as a getter. Still a known-vulnerable component → upgrade.
12. **Q: Severity vs priority?** A: Severity = impact of the defect (S2 for D-SEC-03: silent stock loss);
    priority = order of fixing (P1). D-SEC-01 is S3/P2: information disclosure that aids attackers but no direct damage.
13. **Q: How do these findings link to risks?** A: Each defect names a risk (R-SEC-01 broken access control,
    R-SEC-03 information disclosure, R-INT-01 corrupted shared record, …) with likelihood × impact in §6 of the report.
14. **Q: What would you fix first?** A: D-SEC-03 and D-PERF-01 (integrity of the shared record), then
    D-SEC-01 (one-line change in `app.php`), then headers, API-key handling and page-level checks.
16. **Q: Why are there three ZAP attempts in the evidence folder?** A: Attempts 1 and 2 were real runs whose
    workflow script was too strict for the slower proxied pages (form not yet valid; success toast never
    observed in time), so W2 traffic was missing. We fixed the script (wait for form validity, assert the
    booking response) and attempt 3 covered W1 and W2 for both roles. Earlier outputs are kept, not edited;
    all three found the same 10 alert types.
15. **Q: How do you know the tests didn't change data other suites use?** A: Separate instance `sec` on port
    18084 with its own SQLite file, reset to the golden seed before each run (`global-setup.ts`).
