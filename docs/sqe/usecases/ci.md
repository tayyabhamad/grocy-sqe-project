# CI commands — use-case (E2E) suite

The suite needs one seeded Grocy instance (`e2e`, port 18082) and Chromium. It restores the golden DB
before every test by calling `grocyctl.py reset` from a Playwright fixture, so it must run with
`workers: 1` (set in the config). Works on Windows and on Linux (GitHub Actions `ubuntu-24.04`).

## Commands (repository root)

```bash
# 1. dependencies (once per runner)
composer install --no-interaction --no-progress --prefer-dist
npx --yes yarn@1.22.22 install --frozen-lockfile
(cd tests/team && npm ci --no-audit --no-fund && npx playwright install --with-deps chromium)

# 2. start + seed the instance (first run creates instances/e2e and the golden DB; later runs reset it)
python3 -I tests/team/scripts/grocyctl.py up e2e 18082        # Windows: python -I ...

# 3. run all use-case tests (UC-01 ... UC-06)
cd tests/team && npx playwright test -c e2e/playwright.config.ts

# optional: one member / one use case / one flow
npx playwright test -c e2e/playwright.config.ts e2e/member2-24P-3039
npx playwright test -c e2e/playwright.config.ts -g "UC-04-"
npx playwright test -c e2e/playwright.config.ts -g "UC-01-MAIN"

# 4. stop
python3 -I tests/team/scripts/grocyctl.py stop e2e
```

## Environment variables (all optional)

| Variable | Default | Purpose |
|---|---|---|
| `GROCY_E2E_BASE_URL` | `http://127.0.0.1:18082` | Grocy under test (UI + API read-back) |
| `GROCY_E2E_INSTANCE` | `e2e` | instance name passed to `grocyctl.py reset/info` |
| `GROCY_E2E_PYTHON` | `python` (Windows) / `python3` (others) | interpreter used by the reset fixture |
| `GROCY_E2E_TZ` | `UTC` | browser time zone; must equal PHP's (Grocy default UTC) so "today" matches |
| `PHP_BIN` | `../tools/php/php.exe` or `php` | used by `grocyctl.py` to start the server |
| `CI` | – | when set, `test.only` is forbidden |

## Outputs (upload as artifact)

| Path | Content |
|---|---|
| `docs/sqe/evidence/e2e/html-report/` | Playwright HTML report (open `index.html`) |
| `docs/sqe/evidence/e2e/junit-e2e.xml` | JUnit XML (one `<testcase>` per flow, defect annotations as properties) |
| `docs/sqe/evidence/e2e/results-e2e.json` | Playwright JSON results (incl. `observed` annotations) |
| `docs/sqe/evidence/e2e/screenshots/` | named evidence screenshots of the defect checks |
| `docs/sqe/evidence/e2e/test-results/` | traces/screenshots of unexpected failures (`trace: retain-on-failure`) |
| `instances/e2e.log` | PHP server log |

**Pass criterion:** exit code 0. The 6 defect checks are `test.fail()` — they count as *passed* while the
defect exists ("expected failure") and turn the job **red** when a defect is fixed (then remove the
`test.fail` line and close the defect).

The workflow `.github/workflows/e2e.yml` (owned by the coordinator) already runs exactly steps 1–3 and
uploads `docs/sqe/evidence/e2e` and `instances/e2e.log`.
