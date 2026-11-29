/**
 * Area 3b — automated access matrix for the two workflows (W1 Purchase, W2 Consume) and the two
 * test roles (manager = STOCK, clerk = STOCK_PURCHASE only), plus the anonymous visitor.
 *
 * Every check (1) performs a normal application action as the role, (2) records role, action,
 * expected decision, observed decision and evidence (status / body excerpt / screenshot) into
 * docs/sqe/evidence/area3/security/access-matrix/raw/<ID>.json, and only then (3) asserts the
 * expectation. Known mismatches are marked test.fail() with the defect id, so the run stays
 * meaningful: if the defect is ever fixed the "expected failure" turns into a reported failure.
 */
import { test, expect, Page } from '@playwright/test';
import {
  ADMIN_KEY, BASE_URL, PRODUCT, USERS, apiHeaders, bodyExcerpt, pickProduct, record, waitFormValid, shot, stockAmount, stockLogCount, uiLogin,
} from './support/common';

const manager = `manager — ${USERS.manager.label}`;
const clerk = `clerk — ${USERS.clerk.label}`;

async function toastText(page: Page, kind: 'success' | 'error'): Promise<string> {
  const t = page.locator(`#toast-container .toast-${kind}`).first();
  await t.waitFor({ state: 'visible', timeout: 15_000 });
  return (await t.innerText()).replace(/\s+/g, ' ').trim();
}

test.describe('Access matrix — anonymous visitor', () => {
  test('AC-01 anonymous: open purchase page (UI) is redirected to login', async ({ request }) => {
    const r = await request.get(`${BASE_URL}/purchase`, { maxRedirects: 0 });
    const loc = r.headers()['location'] || '';
    const observed = r.status() === 302 && loc.includes('/login') ? 'Denied' : 'Allowed';
    record({ id: 'AC-01', role: 'anonymous (no session)', action: 'Open purchase page /purchase', channel: 'UI',
      expected: 'Denied', expectedDetail: '302 redirect to /login', observed,
      observedDetail: `HTTP ${r.status()} Location: ${loc}`, evidence: `GET /purchase -> ${r.status()}`, linked: 'FR-10' });
    expect(r.status()).toBe(302);
    expect(loc).toContain('/login');
  });

  test('AC-02 anonymous: read shared record via API is rejected with 401', async ({ request }) => {
    const r = await request.get(`${BASE_URL}/api/stock/products/${PRODUCT.keyboard}`);
    const observed = r.status() === 401 ? 'Denied' : 'Allowed';
    record({ id: 'AC-02', role: 'anonymous (no API key)', action: 'Read product stock GET /api/stock/products/1', channel: 'API',
      expected: 'Denied', expectedDetail: 'HTTP 401', observed, observedDetail: `HTTP ${r.status()}`,
      evidence: `body: "${await bodyExcerpt(r, 80)}"`, linked: 'FR-11' });
    expect(r.status()).toBe(401);
  });
});

test.describe('Access matrix — W1 Purchase', () => {
  for (const role of ['manager', 'clerk'] as const) {
    const id = role === 'manager' ? 'AC-03' : 'AC-04';
    test(`${id} ${role}: open purchase page (UI) is allowed`, async ({ page }) => {
      await uiLogin(page, role);
      const resp = await page.goto(`${BASE_URL}/purchase`);
      const formVisible = await page.locator('#purchase-form').isVisible();
      const png = await shot(page, id);
      const observed = resp?.status() === 200 && formVisible ? 'Allowed' : 'Denied';
      record({ id, role: role === 'manager' ? manager : clerk, action: 'Open purchase page /purchase', channel: 'UI',
        expected: 'Allowed', expectedDetail: 'HTTP 200, purchase form shown', observed,
        observedDetail: `HTTP ${resp?.status()}, #purchase-form visible=${formVisible}`, evidence: 'page.goto status + DOM', screenshot: png, linked: 'FR-01, FR-10' });
      expect(resp?.status()).toBe(200);
      expect(formVisible).toBe(true);
    });
  }

  test('AC-05 clerk: purchase via UI form (W1) is allowed and stock rises', async ({ page, request }) => {
    const before = await stockAmount(request, PRODUCT.keyboard);
    await uiLogin(page, 'clerk');
    await page.goto(`${BASE_URL}/purchase`);
    await pickProduct(page, 'SQE Keyboard', PRODUCT.keyboard);
    await page.locator('#display_amount').fill('2');
    await page.locator('#display_amount').press('Tab');
    await waitFormValid(page, 'purchase-form');
    const [post] = await Promise.all([
      page.waitForResponse((r) => r.url().includes(`/api/stock/products/${PRODUCT.keyboard}/add`) && r.request().method() === 'POST'),
      page.locator('#save-purchase-button').click(),
    ]);
    const toast = await toastText(page, 'success');
    const png = await shot(page, 'AC-05');
    const after = await stockAmount(request, PRODUCT.keyboard);
    const observed = post.status() === 200 && after === before + 2 ? 'Allowed' : 'Denied';
    record({ id: 'AC-05', role: clerk, action: 'Purchase 2 x SQE Keyboard via /purchase form', channel: 'UI',
      expected: 'Allowed', expectedDetail: 'POST .../add 200, toast "Added …", stock +2', observed,
      observedDetail: `POST .../add -> ${post.status()}; toast "${toast.slice(0, 60)}"; stock ${before} -> ${after}`,
      evidence: 'browser network response + API stock read', screenshot: png, linked: 'W1, FR-01, FR-10' });
    expect(post.status()).toBe(200);
    expect(toast).toContain('Added');
    expect(after).toBe(before + 2);
  });

  for (const role of ['clerk', 'manager'] as const) {
    const id = role === 'clerk' ? 'AC-06' : 'AC-07';
    test(`${id} ${role}: purchase via API (W1) is allowed`, async ({ request }) => {
      const before = await stockAmount(request, PRODUCT.keyboard);
      const r = await request.post(`${BASE_URL}/api/stock/products/${PRODUCT.keyboard}/add`,
        { headers: apiHeaders(role), data: { amount: 1, transaction_type: 'purchase', price: 10 } });
      const after = await stockAmount(request, PRODUCT.keyboard);
      const observed = r.status() === 200 && after === before + 1 ? 'Allowed' : 'Denied';
      record({ id, role: role === 'manager' ? manager : clerk, action: 'POST /api/stock/products/1/add {amount:1}', channel: 'API',
        expected: 'Allowed', expectedDetail: 'HTTP 200 + booking returned, stock +1', observed,
        observedDetail: `HTTP ${r.status()}; stock ${before} -> ${after}`, evidence: `body: "${await bodyExcerpt(r, 120)}"`, linked: 'W1, FR-01, FR-10' });
      expect(r.status()).toBe(200);
      expect(after).toBe(before + 1);
    });
  }
});

test.describe('Access matrix — W2 Consume', () => {
  test('AC-08 manager: consume via UI form (W2) is allowed and stock falls', async ({ page, request }) => {
    const before = await stockAmount(request, PRODUCT.mouse);
    await uiLogin(page, 'manager');
    await page.goto(`${BASE_URL}/consume`);
    await pickProduct(page, 'SQE Mouse', PRODUCT.mouse);
    await page.locator('#display_amount').fill('1');
    await page.locator('#display_amount').press('Tab');
    await waitFormValid(page, 'consume-form');
    const [post] = await Promise.all([
      page.waitForResponse((r) => r.url().includes(`/api/stock/products/${PRODUCT.mouse}/consume`) && r.request().method() === 'POST'),
      page.locator('#save-consume-button').click(),
    ]);
    const toast = await toastText(page, 'success');
    const png = await shot(page, 'AC-08');
    const after = await stockAmount(request, PRODUCT.mouse);
    const observed = post.status() === 200 && after === before - 1 ? 'Allowed' : 'Denied';
    record({ id: 'AC-08', role: manager, action: 'Consume 1 x SQE Mouse via /consume form', channel: 'UI',
      expected: 'Allowed', expectedDetail: 'POST .../consume 200, toast "Removed …", stock -1', observed,
      observedDetail: `POST .../consume -> ${post.status()}; toast "${toast.slice(0, 60)}"; stock ${before} -> ${after}`,
      evidence: 'browser network response + API stock read', screenshot: png, linked: 'W2, FR-05, FR-10' });
    expect(post.status()).toBe(200);
    expect(toast).toContain('Removed');
    expect(after).toBe(before - 1);
  });

  test('AC-09 manager: consume via API (W2) is allowed', async ({ request }) => {
    const before = await stockAmount(request, PRODUCT.mouse);
    const r = await request.post(`${BASE_URL}/api/stock/products/${PRODUCT.mouse}/consume`,
      { headers: apiHeaders('manager'), data: { amount: 1, transaction_type: 'consume', spoiled: false } });
    const after = await stockAmount(request, PRODUCT.mouse);
    const observed = r.status() === 200 && after === before - 1 ? 'Allowed' : 'Denied';
    record({ id: 'AC-09', role: manager, action: 'POST /api/stock/products/2/consume {amount:1}', channel: 'API',
      expected: 'Allowed', expectedDetail: 'HTTP 200, stock -1', observed,
      observedDetail: `HTTP ${r.status()}; stock ${before} -> ${after}`, evidence: `body: "${await bodyExcerpt(r, 120)}"`, linked: 'W2, FR-05, FR-10' });
    expect(r.status()).toBe(200);
    expect(after).toBe(before - 1);
  });

  test('AC-10 clerk: consume via API (W2) is denied with 403 and nothing changes', async ({ request }) => {
    const before = await stockAmount(request, PRODUCT.mouse);
    const logBefore = await stockLogCount(request, PRODUCT.mouse);
    const r = await request.post(`${BASE_URL}/api/stock/products/${PRODUCT.mouse}/consume`,
      { headers: apiHeaders('clerk'), data: { amount: 1, transaction_type: 'consume', spoiled: false } });
    const body = await r.text();
    const after = await stockAmount(request, PRODUCT.mouse);
    const logAfter = await stockLogCount(request, PRODUCT.mouse);
    const observed = r.status() === 403 && after === before && logAfter === logBefore ? 'Denied' : 'Allowed';
    record({ id: 'AC-10', role: clerk, action: 'POST /api/stock/products/2/consume {amount:1}', channel: 'API',
      expected: 'Denied', expectedDetail: 'HTTP 403 "Permission missing: STOCK_CONSUME", stock and journal unchanged', observed,
      observedDetail: `HTTP ${r.status()}; stock ${before} -> ${after}; stock_log rows ${logBefore} -> ${logAfter}`,
      evidence: `body: "${body.replace(/\s+/g, ' ').slice(0, 160)}"`, linked: 'W2, FR-10, BR-01' });
    expect(r.status()).toBe(403);
    expect(JSON.parse(body).error_message).toBe('Permission missing: STOCK_CONSUME');
    expect(after).toBe(before);
    expect(logAfter).toBe(logBefore);
  });

  test('AC-11 clerk: consume via UI form (W2) is denied by the server and stock is unchanged', async ({ page, request }) => {
    const before = await stockAmount(request, PRODUCT.mouse);
    await uiLogin(page, 'clerk');
    await page.goto(`${BASE_URL}/consume`);
    await pickProduct(page, 'SQE Mouse', PRODUCT.mouse);
    await page.locator('#display_amount').fill('1');
    await page.locator('#display_amount').press('Tab');
    await waitFormValid(page, 'consume-form');
    const [post] = await Promise.all([
      page.waitForResponse((r) => r.url().includes(`/api/stock/products/${PRODUCT.mouse}/consume`) && r.request().method() === 'POST'),
      page.locator('#save-consume-button').click(),
    ]);
    const toast = await toastText(page, 'error');
    const png = await shot(page, 'AC-11');
    const after = await stockAmount(request, PRODUCT.mouse);
    const observed = post.status() === 403 && after === before ? 'Denied' : 'Allowed';
    record({ id: 'AC-11', role: clerk, action: 'Submit /consume form for 1 x SQE Mouse', channel: 'UI',
      expected: 'Denied', expectedDetail: 'server rejects (403), error shown, stock unchanged', observed,
      observedDetail: `POST .../consume -> ${post.status()}; error toast "${toast.slice(0, 50)}"; stock ${before} -> ${after}`,
      evidence: 'browser network response + API stock read', screenshot: png, linked: 'W2, FR-10' });
    expect(post.status()).toBe(403);
    expect(after).toBe(before);
  });

  test('AC-12 clerk: open consume page (UI) — expected server-side denial [D-SEC-02]', async ({ page }) => {
    test.fail(true, 'D-SEC-02: UI pages perform no server-side permission check; /consume is served to a user without STOCK_CONSUME');
    await uiLogin(page, 'clerk');
    const resp = await page.goto(`${BASE_URL}/consume`);
    const formVisible = await page.locator('#consume-form').isVisible();
    const navDisabled = await page.locator('li.permission-STOCK_CONSUME').first().getAttribute('class');
    const png = await shot(page, 'AC-12');
    const observed = resp?.status() === 200 && formVisible ? 'Allowed' : 'Denied';
    record({ id: 'AC-12', role: clerk, action: 'Open consume page /consume', channel: 'UI',
      expected: 'Denied', expectedDetail: 'HTTP 403 (least privilege, server-side check like /users)', observed,
      observedDetail: `HTTP ${resp?.status()}, #consume-form visible=${formVisible}; menu entry only greyed out client-side (class "${(navDisabled || '').includes('disabled') ? 'disabled not-allowed' : navDisabled}")`,
      evidence: 'page.goto status + DOM', screenshot: png, linked: 'FR-10', defect: 'D-SEC-02' });
    expect(resp?.status()).toBe(403);
  });
});

test.describe('Access matrix — undo, journal, administration (W1+W2)', () => {
  test('AC-13/AC-14 undo booking: clerk denied (403), manager allowed', async ({ request }) => {
    // A distinct note keeps this stock entry from being merged with earlier identical entries by
    // StockService::CompactStockEntries (see D-SEC-03), so the undo affects exactly this booking.
    const add = await request.post(`${BASE_URL}/api/stock/products/${PRODUCT.keyboard}/add`,
      { headers: apiHeaders('manager'), data: { amount: 1, transaction_type: 'purchase', price: 10, note: 'AC-13 undo probe' } });
    expect(add.status()).toBe(200);
    const bookingId = (await add.json())[0].id;
    const before = await stockAmount(request, PRODUCT.keyboard);

    const rc = await request.post(`${BASE_URL}/api/stock/bookings/${bookingId}/undo`, { headers: apiHeaders('clerk'), data: {} });
    const rcBody = await rc.text();
    const afterClerk = await stockAmount(request, PRODUCT.keyboard);
    record({ id: 'AC-13', role: clerk, action: `Undo purchase booking ${bookingId} POST /api/stock/bookings/{id}/undo`, channel: 'API',
      expected: 'Denied', expectedDetail: 'HTTP 403 "Permission missing: STOCK_EDIT", booking stays active', observed: rc.status() === 403 && afterClerk === before ? 'Denied' : 'Allowed',
      observedDetail: `HTTP ${rc.status()}; stock ${before} -> ${afterClerk}`, evidence: `body: "${rcBody.replace(/\s+/g, ' ').slice(0, 120)}"`, linked: 'FR-09, FR-10, BR-04' });

    const rm = await request.post(`${BASE_URL}/api/stock/bookings/${bookingId}/undo`, { headers: apiHeaders('manager'), data: {} });
    const afterMgr = await stockAmount(request, PRODUCT.keyboard);
    const booking = await (await request.get(`${BASE_URL}/api/stock/bookings/${bookingId}`, { headers: apiHeaders('manager') })).json();
    record({ id: 'AC-14', role: manager, action: `Undo purchase booking ${bookingId} POST /api/stock/bookings/{id}/undo`, channel: 'API',
      expected: 'Allowed', expectedDetail: 'HTTP 204/200, booking undone=1, stock -1', observed: rm.status() < 300 && Number(booking.undone) === 1 ? 'Allowed' : 'Denied',
      observedDetail: `HTTP ${rm.status()}; undone=${booking.undone}; stock ${afterClerk} -> ${afterMgr}`, evidence: 'API status + GET /api/stock/bookings/{id}', linked: 'FR-09, FR-10, BR-04' });

    expect(rc.status()).toBe(403);
    expect(JSON.parse(rcBody).error_message).toBe('Permission missing: STOCK_EDIT');
    expect(afterClerk).toBe(before);
    expect(rm.status()).toBeLessThan(300);
    expect(Number(booking.undone)).toBe(1);
    expect(afterMgr).toBe(before - 1);
  });

  test('AC-15 clerk: view stock journal (UI) is allowed (read-only)', async ({ page }) => {
    await uiLogin(page, 'clerk');
    const resp = await page.goto(`${BASE_URL}/stockjournal`);
    const table = await page.locator('#stock-journal-table').isVisible();
    const png = await shot(page, 'AC-15');
    record({ id: 'AC-15', role: clerk, action: 'Open stock journal /stockjournal', channel: 'UI',
      expected: 'Allowed', expectedDetail: 'HTTP 200, journal table shown (clerk may view stock)', observed: resp?.status() === 200 && table ? 'Allowed' : 'Denied',
      observedDetail: `HTTP ${resp?.status()}, #stock-journal-table visible=${table}`, evidence: 'page.goto status + DOM', screenshot: png, linked: 'FR-09, FR-11' });
    expect(resp?.status()).toBe(200);
  });

  for (const role of ['clerk', 'manager'] as const) {
    const id = role === 'clerk' ? 'AC-16' : 'AC-17';
    test(`${id} ${role}: user administration page (UI) is denied with 403`, async ({ page }) => {
      await uiLogin(page, role);
      const resp = await page.goto(`${BASE_URL}/users`);
      const png = await shot(page, id);
      const text = (await page.locator('body').innerText()).replace(/\s+/g, ' ');
      record({ id, role: role === 'manager' ? manager : clerk, action: 'Open user administration /users', channel: 'UI',
        expected: 'Denied', expectedDetail: 'HTTP 403 (needs USERS_READ)', observed: resp?.status() === 403 ? 'Denied' : 'Allowed',
        observedDetail: `HTTP ${resp?.status()}`, evidence: `page text: "${text.slice(0, 90)}"`, screenshot: png, linked: 'Roles table (user admin denied)' });
      expect(resp?.status()).toBe(403);
    });
  }

  test('AC-18 clerk: create user via API is denied with 403', async ({ request }) => {
    const r = await request.post(`${BASE_URL}/api/users`, { headers: apiHeaders('clerk'),
      data: { username: 'sqe-should-not-exist', password: 'Never#2026', first_name: 'X', last_name: 'Y' } });
    const users = await request.get(`${BASE_URL}/api/users`, { headers: { 'GROCY-API-KEY': ADMIN_KEY } });
    const created = (await users.json()).some((u: { username: string }) => u.username === 'sqe-should-not-exist');
    record({ id: 'AC-18', role: clerk, action: 'POST /api/users (create user)', channel: 'API',
      expected: 'Denied', expectedDetail: 'HTTP 403 "Permission missing: USERS_CREATE", no user created', observed: r.status() === 403 && !created ? 'Denied' : 'Allowed',
      observedDetail: `HTTP ${r.status()}; user created=${created}`, evidence: `body: "${await bodyExcerpt(r, 90)}"`, linked: 'Roles table (user admin denied)' });
    expect(r.status()).toBe(403);
    expect(created).toBe(false);
  });

  test('AC-19 manager: list users via API is denied with 403', async ({ request }) => {
    const r = await request.get(`${BASE_URL}/api/users`, { headers: apiHeaders('manager') });
    record({ id: 'AC-19', role: manager, action: 'GET /api/users (list users)', channel: 'API',
      expected: 'Denied', expectedDetail: 'HTTP 403 (needs USERS_READ)', observed: r.status() === 403 ? 'Denied' : 'Allowed',
      observedDetail: `HTTP ${r.status()}`, evidence: `body: "${await bodyExcerpt(r, 90)}"`, linked: 'Roles table (user admin denied)' });
    expect(r.status()).toBe(403);
  });

  test('AC-20 clerk: list API keys / sessions via generic objects API is refused', async ({ request }) => {
    const k = await request.get(`${BASE_URL}/api/objects/api_keys`, { headers: apiHeaders('clerk') });
    const s = await request.get(`${BASE_URL}/api/objects/sessions`, { headers: apiHeaders('clerk') });
    const kb = await bodyExcerpt(k, 80);
    const leaked = kb.includes('sqe-');
    record({ id: 'AC-20', role: clerk, action: 'GET /api/objects/api_keys and /api/objects/sessions', channel: 'API',
      expected: 'Denied', expectedDetail: 'refused (entity not listable), no key material', observed: k.status() >= 400 && s.status() >= 400 && !leaked ? 'Denied' : 'Allowed',
      observedDetail: `api_keys HTTP ${k.status()}, sessions HTTP ${s.status()}, key material in body=${leaked}`, evidence: `body: "${kb}"`, linked: 'api_keys / sessions tables' });
    expect(k.status()).toBeGreaterThanOrEqual(400);
    expect(s.status()).toBeGreaterThanOrEqual(400);
    expect(leaked).toBe(false);
  });
});
