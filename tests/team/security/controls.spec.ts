/**
 * Area 3b — review of security controls relevant to Grocy, corroborated by observed behaviour.
 * Each check records expected vs observed into docs/sqe/evidence/area3/security/controls/raw/<ID>.json
 * before asserting. Checks that document a known weakness are marked test.fail() with the defect id.
 * Only normal application requests are sent (no fuzzing, no brute force, no attack payloads).
 */
import { test, expect } from '@playwright/test';
import { ADMIN_KEY, BASE_URL, PRODUCT, USERS, apiHeaders, bodyExcerpt, recordControl, stockAmount, uiLogin } from './support/common';

test.describe('Security controls', () => {
  test('SC-01 session cookie attributes after login (without "remember me")', async ({ page, context }) => {
    await uiLogin(page, 'manager');
    const c = (await context.cookies()).find((x) => x.name === 'grocy_session_access_token');
    expect(c, 'access-token cookie is set').toBeTruthy();
    const observed = `HttpOnly=${c!.httpOnly}, SameSite=${c!.sameSite}, Secure=${c!.secure}, expires=${c!.expires === -1 ? 'session' : new Date(c!.expires * 1000).toISOString()}, path=${c!.path}`;
    const ok = c!.httpOnly && c!.sameSite === 'Lax' && c!.expires === -1;
    recordControl({ id: 'SC-01', control: 'Session management', check: 'Attributes of grocy_session_access_token',
      expected: 'HttpOnly, SameSite=Lax or Strict, session cookie; Secure when served over HTTPS', observed,
      meetsExpectation: ok, evidence: 'Playwright context.cookies() after UI login', source: 'middleware/Auth/BaseAuthMiddleware.php SetSessionCookie()' });
    expect(c!.httpOnly).toBe(true);
    expect(c!.sameSite).toBe('Lax');
    expect(c!.expires).toBe(-1);
  });

  test('SC-02 "remember me" cookie lifetime and Secure flag [D-SEC-06]', async ({ page, context }) => {
    test.fail(true, 'D-SEC-06: session cookies never get the Secure flag (not even behind HTTPS) and the remember-me token lives 180 days');
    await page.goto(`${BASE_URL}/login`);
    await page.locator('#username').fill(USERS.clerk.username);
    await page.locator('#password_input').fill(USERS.clerk.password);
    await page.locator('label[for=remember_me]').click();
    await Promise.all([page.waitForURL((u) => !u.pathname.endsWith('/login')), page.locator('#login-button').click()]);
    const c = (await context.cookies()).find((x) => x.name === 'grocy_session_remember_me_token');
    expect(c, 'remember-me cookie is set').toBeTruthy();
    const days = Math.round((c!.expires * 1000 - Date.now()) / 86_400_000);
    recordControl({ id: 'SC-02', control: 'Session management', check: 'grocy_session_remember_me_token lifetime / Secure',
      expected: 'Secure flag configurable for HTTPS deployments; long-lived token bounded (e.g. <= 30 days)', observed: `HttpOnly=${c!.httpOnly}, SameSite=${c!.sameSite}, Secure=${c!.secure}, lifetime ≈ ${days} days`,
      meetsExpectation: false, evidence: 'Playwright context.cookies() after login with "Remember Me"', source: 'services/SessionService.php (SESSION_TOKEN_EXPIRATION_SECONDS_REMEMBER_ME = 15552000)', defect: 'D-SEC-06' });
    expect(c!.secure).toBe(true);
  });

  test('SC-03 403 API error must not disclose stack trace / server paths [D-SEC-01]', async ({ request }) => {
    test.fail(true, 'D-SEC-01: app.php calls addErrorMiddleware(true, …) so error_details (stack trace, file, line) are always returned');
    const r = await request.post(`${BASE_URL}/api/stock/products/${PRODUCT.mouse}/consume`,
      { headers: apiHeaders('clerk'), data: { amount: 1, transaction_type: 'consume' } });
    const j = await r.json();
    const trace: string = j.error_details?.stack_trace ?? '';
    const file: string = j.error_details?.file ?? '';
    recordControl({ id: 'SC-03', control: 'Error handling / information disclosure (A-03)', check: 'Body of 403 "Permission missing" API response (MODE=production)',
      expected: 'only error_message; no stack trace, file path or line', observed: `HTTP ${r.status()}; error_details present=${!!j.error_details}; file="${file}"; line=${j.error_details?.line}; stack_trace ${trace.split('\n').length} frames, first: "${trace.split('\n')[0]?.slice(0, 110)}"`,
      meetsExpectation: !j.error_details, evidence: 'raw body saved in controls/raw/SC-03.json', source: 'app.php line 121, controllers/ExceptionController.php', defect: 'D-SEC-01' });
    expect(r.status()).toBe(403);
    expect(j.error_details).toBeUndefined();
  });

  test('SC-04 unknown API route must answer 404, not an empty 200 [D-SEC-07]', async ({ request }) => {
    test.fail(true, 'D-SEC-07: the CORS catch-all $app->any("/api/{routes:.+}") answers every method on unknown API paths with an empty 200');
    const g = await request.get(`${BASE_URL}/api/stock/does-not-exist`, { headers: apiHeaders('clerk') });
    const p = await request.post(`${BASE_URL}/api/stock/products/${PRODUCT.keyboard}/purchase`, { headers: apiHeaders('clerk'), data: { amount: 1 } });
    const gBody = await g.text();
    const after = await stockAmount(request, PRODUCT.keyboard);
    recordControl({ id: 'SC-04', control: 'Error handling / robustness of the API surface', check: 'GET /api/stock/does-not-exist and POST to a mistyped stock endpoint (…/purchase instead of …/add)',
      expected: 'HTTP 404 with a JSON error_message (client learns the call did nothing)', observed: `GET -> HTTP ${g.status()} body length ${gBody.length}; POST -> HTTP ${p.status()} body length ${(await p.text()).length}; keyboard stock afterwards ${after}`,
      meetsExpectation: g.status() === 404 && p.status() === 404, evidence: `content-type: ${g.headers()['content-type']}`, source: 'routes.php lines 273-277 (CORS preflight catch-all registered with any())', defect: 'D-SEC-07' });
    expect(g.status()).toBe(404);
    expect(p.status()).toBe(404);
  });

  test('SC-05 business-rule rejection message reveals raw SQL error text? (consume > stock)', async ({ request }) => {
    const r = await request.post(`${BASE_URL}/api/stock/products/${PRODUCT.mouse}/consume`,
      { headers: apiHeaders('manager'), data: { amount: 9999, transaction_type: 'consume' } });
    const body = await r.text();
    const leaks = /SQLSTATE|stack_trace|[A-Z]:\\\\|\/home\//.test(body);
    recordControl({ id: 'SC-05', control: 'Error handling / information disclosure (A-03)', check: 'Body of 400 business-rule rejection (BR-01)',
      expected: 'HTTP 400 with a user-level message only', observed: `HTTP ${r.status()}; leaks internals=${leaks}`,
      meetsExpectation: r.status() === 400 && !leaks, evidence: `body: "${body.slice(0, 160)}"`, source: 'controllers/Api/BaseApiController.php GenericErrorResponse()' });
    expect(r.status()).toBe(400);
    expect(leaks).toBe(false);
  });

  test('SC-06 HTTP security headers on HTML and API responses [D-SEC-04]', async ({ request }) => {
    test.fail(true, 'D-SEC-04: no X-Content-Type-Options / X-Frame-Options / CSP; X-Powered-By discloses the PHP version');
    const html = await request.get(`${BASE_URL}/login`);
    const api = await request.get(`${BASE_URL}/api/stock/products/${PRODUCT.keyboard}`, { headers: apiHeaders('clerk') });
    const h = html.headers();
    const a = api.headers();
    const want = ['x-content-type-options', 'x-frame-options', 'content-security-policy', 'referrer-policy'];
    const missing = want.filter((k) => !(k in h));
    recordControl({ id: 'SC-06', control: 'Security headers / clickjacking / fingerprinting', check: 'Response headers of GET /login and GET /api/stock/products/1',
      expected: `${want.join(', ')} present; no X-Powered-By`, observed: `/login missing: ${missing.join(', ') || 'none'}; X-Powered-By="${h['x-powered-by'] ?? ''}"; API: Access-Control-Allow-Origin="${a['access-control-allow-origin'] ?? ''}", X-Powered-By="${a['x-powered-by'] ?? ''}"`,
      meetsExpectation: missing.length === 0 && !h['x-powered-by'], evidence: `/login headers: ${JSON.stringify(h)}`, source: 'no header middleware in app.php; php.ini expose_php', defect: 'D-SEC-04' });
    expect(missing).toEqual([]);
    expect(h['x-powered-by']).toBeUndefined();
  });

  test('SC-07 login failure does not reveal whether the user name exists', async ({ request }) => {
    const wrongPw = await request.post(`${BASE_URL}/login`, { form: { username: 'manager', password_base64: Buffer.from('not-the-password').toString('base64') }, maxRedirects: 0 });
    const noUser = await request.post(`${BASE_URL}/login`, { form: { username: 'no-such-user-sqe', password_base64: Buffer.from('not-the-password').toString('base64') }, maxRedirects: 0 });
    const same = wrongPw.status() === noUser.status() && wrongPw.headers()['location'] === noUser.headers()['location'];
    const cookieSet = (wrongPw.headers()['set-cookie'] || '').includes('grocy_session_access_token=') && !(wrongPw.headers()['set-cookie'] || '').includes('deleted');
    recordControl({ id: 'SC-07', control: 'Authentication', check: 'Response to wrong password vs unknown user',
      expected: 'identical generic response, no session cookie', observed: `wrong password: ${wrongPw.status()} → ${wrongPw.headers()['location']}; unknown user: ${noUser.status()} → ${noUser.headers()['location']}; session cookie issued=${cookieSet}`,
      meetsExpectation: same && !cookieSet, evidence: 'two POST /login requests (one each)', source: 'controllers/LoginController.php ProcessLogin(), DefaultAuthMiddleware::ProcessLogin()' });
    expect(same).toBe(true);
    expect(cookieSet).toBe(false);
  });

  test('SC-08 state-changing API rejects a non-JSON body (blocks HTML-form CSRF "simple request")', async ({ page, request }) => {
    await uiLogin(page, 'manager');
    const before = await stockAmount(request, PRODUCT.keyboard);
    // Same session cookie as the browser, but a form-encoded body - what a cross-site <form> could send.
    const r = await page.request.post(`${BASE_URL}/api/stock/products/${PRODUCT.keyboard}/add`,
      { form: { amount: '1', transaction_type: 'purchase' } });
    const after = await stockAmount(request, PRODUCT.keyboard);
    recordControl({ id: 'SC-08', control: 'CSRF protection', check: 'POST …/add with valid session cookie but Content-Type application/x-www-form-urlencoded',
      expected: 'rejected (400 Bad Content-Type), stock unchanged', observed: `HTTP ${r.status()}; stock ${before} -> ${after}`,
      meetsExpectation: r.status() === 400 && after === before, evidence: `body: "${await bodyExcerpt(r, 80)}"`,
      source: 'controllers/Api/BaseApiController.php GetParsedAndFilteredRequestBody() (Content-Type must be application/json) + SameSite=Lax cookie; no anti-CSRF token anywhere' });
    expect(r.status()).toBe(400);
    expect(after).toBe(before);
  });

  test('SC-09 API key handling: accepted in URL query string [D-SEC-05]', async ({ request }) => {
    test.fail(true, 'D-SEC-05: API keys are accepted as ?GROCY-API-KEY=… (leaks into logs/history/Referer) and stored in plaintext');
    const r = await request.get(`${BASE_URL}/api/stock/products/${PRODUCT.keyboard}?GROCY-API-KEY=${USERS.clerk.apiKey}`);
    recordControl({ id: 'SC-09', control: 'API-key handling', check: 'GET /api/stock/products/1 with the key in the query string instead of the header',
      expected: 'rejected (401) - keys only in the GROCY-API-KEY header', observed: `HTTP ${r.status()}`,
      meetsExpectation: r.status() === 401, evidence: 'one GET request; key value is a synthetic seed key', source: 'middleware/Auth/ApiKeyAuthMiddleware.php ("Not recommended, but it\'s also possible…"), services/ApiKeyService.php (plain-text compare)', defect: 'D-SEC-05' });
    expect(r.status()).toBe(401);
  });

  test('SC-10 integrity: undoing one purchase must not remove stock of other purchases [D-SEC-03]', async ({ request }) => {
    test.fail(true, 'D-SEC-03: CompactStockEntries merges identical stock entries; UndoBooking then deletes the merged row');
    const body = { amount: 1, transaction_type: 'purchase', price: 2.25, best_before_date: '2999-12-31', note: 'SC-10 merge probe' };
    const before = await stockAmount(request, PRODUCT.keyboard);
    const a = await request.post(`${BASE_URL}/api/stock/products/${PRODUCT.keyboard}/add`, { headers: apiHeaders('clerk'), data: body });
    const b = await request.post(`${BASE_URL}/api/stock/products/${PRODUCT.keyboard}/add`, { headers: apiHeaders('manager'), data: body });
    expect(a.status()).toBe(200);
    expect(b.status()).toBe(200);
    const bookingB = (await b.json())[0].id;
    const mid = await stockAmount(request, PRODUCT.keyboard);
    const u = await request.post(`${BASE_URL}/api/stock/bookings/${bookingB}/undo`, { headers: apiHeaders('manager'), data: {} });
    const after = await stockAmount(request, PRODUCT.keyboard);
    const bookingA = (await a.json())[0].id;
    const aState = await (await request.get(`${BASE_URL}/api/stock/bookings/${bookingA}`, { headers: { 'GROCY-API-KEY': ADMIN_KEY } })).json();
    recordControl({ id: 'SC-10', control: 'Data integrity of the shared record (W1/W2 undo)', check: 'clerk buys 1, manager buys 1 identical, manager undoes only his booking',
      expected: `stock ${before} -> ${before + 2} -> ${before + 1}; clerk's booking still backed by stock`, observed: `stock ${before} -> ${mid} -> ${after} (undo HTTP ${u.status()}); clerk booking ${bookingA} undone=${aState.undone}, stock_id=${aState.stock_id}`,
      meetsExpectation: after === before + 1, evidence: 'API reads of /api/stock/products/1 and /api/stock/bookings/{id}', source: 'services/StockService.php CompactStockEntries() L1780, UndoBooking() L1485', defect: 'D-SEC-03' });
    expect(mid).toBe(before + 2);
    expect(after).toBe(before + 1);
  });
});
