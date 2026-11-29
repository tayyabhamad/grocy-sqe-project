# 01 — Reproducible setup, start, seed and reset

All commands run from the repository root. Windows (PowerShell or Git Bash) and Linux (CI) are both supported.

## Prerequisites (versions used)

| Tool | Version | Notes |
|---|---|---|
| PHP | 8.5.13 NTS x64 (Windows) / 8.5 via `shivammathur/setup-php` (CI) | extensions: pdo_sqlite, sqlite3, gd, intl, mbstring, fileinfo, curl, openssl, zip |
| SQLite (linked into PHP) | **3.53.4** on Windows | PHP 8.5.13 for Windows ships 3.54.1, which breaks Grocy (defect ENV-01). Replace `php\libsqlite3.dll` with `sqlite3.dll` from `sqlite-dll-win-x64-3530400.zip` (sqlite.org). Linux CI uses the distro SQLite. |
| Composer | 2.11.3 | |
| Node.js / npm | 24.19.0 / 11.17.0 | front-end packages via `yarn@1.22.22` (npx) |
| Python | 3.12.10 | test scripts, API tests |
| Xdebug | 3.5.3 | coverage (statement + branch/path) |
| k6 | 2.4.0 | performance |
| OWASP ZAP | 2.17.0 | passive scan |
| Java | OpenJDK 21 | ZAP, SonarQube scanner |

Windows set-up used by the team: tools unpacked next to the repository in `..\tools\` (`..\tools\php\php.exe`,
`..\tools\composer.phar`, `..\tools\k6.exe`, `..\tools\ZAP_2.17.0\`). `grocyctl.py` finds PHP there
automatically; otherwise set `PHP_BIN` or put `php` on `PATH`.

## Install

```bash
php ../tools/composer.phar install --no-interaction      # PHP dependencies -> packages/
npx --yes yarn@1.22.22 install --frozen-lockfile         # front-end packages -> public/packages/
```

## Start, seed, reset, stop (isolated instances)

```bash
python -I tests/team/scripts/grocyctl.py up    dev 18080   # 1st run: create instances/dev, start, migrate, seed, snapshot
python -I tests/team/scripts/grocyctl.py reset dev         # restore the seeded snapshot (between test runs)
python -I tests/team/scripts/grocyctl.py info  dev         # ids, users, API keys of the seeded data (JSON)
python -I tests/team/scripts/grocyctl.py stop  dev
python -I tests/team/scripts/grocyctl.py destroy dev       # delete the instance folder
```

Each instance is a separate data folder (`GROCY_DATAPATH=instances/<name>`) with its own SQLite
database, served by `php -S 127.0.0.1:<port> -t public`. Port plan used by the suites:

| Instance | Port | Used by |
|---|---|---|
| dev | 18080 | manual exploration, CI smoke |
| api | 18081 | API & integration tests |
| e2e | 18082 | use-case Playwright tests |
| ux | 18083 | usability & accessibility |
| sec | 18084 | security (Playwright through ZAP) |
| perf | 18085 | k6 load runs, recovery test |

Open http://127.0.0.1:18080 and log in as `manager` / `Manager#2026` or `clerk` / `Clerk#2026`
(synthetic test accounts, see `docs/sqe/00-test-basis.md`).
