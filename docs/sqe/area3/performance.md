# Area 3b — Performance and recovery (Member 3, 24I-3061)

## 1. Operation under test and targets (written before any run)

### 1.1 Selected operation

`GET /api/stock/products/{productId}` with `productId = 1` (*SQE Keyboard*, the shared record of W1/W2),
authenticated with the manager's API key (`GROCY-API-KEY` header).

Why this operation:

* **Used by both workflows.** The purchase screen calls it when a product is picked and again when the
  form is submitted (`public/viewjs/purchase.js` lines 26 and 272); the consume screen calls it before
  every consume and when a product is picked (`public/viewjs/consume.js` lines 42, 178, 329, 374) and the
  product card calls it too (`public/viewjs/components/productcard.js` line 5). It is the request a user
  waits on in both W1 and W2 before the form becomes usable.
* **It reads the shared record** (`stock_amount`, stock entries, last price, locations) through
  `StockService::GetProductDetails`, which joins several SQLite views — it is one of the heavier reads.
* **Read-only (for stock data)**, so four runs can start from identical data and be compared. The write
  path (purchase POST) is covered by the failure-and-recovery test in section 3.

### 1.2 Targets (committed before the first k6 run)

| Workload | Meaning | p95 response-time limit | Acceptable unexpected failures | Why these values |
|---|---|---|---|---|
| **1 VU** (baseline) | one clerk at the counter repeatedly looking products up, no think time | **≤ 500 ms** | **≤ 0.1 %** | A product lookup is an interactive step; Nielsen's 1 s limit keeps the user's flow, and each screen issues ~2 calls of this endpoint per product, so one call may use about half of that budget. With one user there is no contention, so practically every failure is a defect — 0.1 % only tolerates a one-off socket hiccup on the dev machine. |
| **5 VUs** (concurrent) | five staff of a small shop working at the same moment, no think time (closed loop, worst-case burst) | **≤ 1500 ms** | **≤ 1 %** | PHP's built-in web server on Windows is single-process, so concurrent requests queue; with 5 clients a request may wait for up to 4 others, so a ~3× budget over the baseline is still "tolerable" for a lookup (< 2 s, below the point where users lose attention). Failures stay low because the operation is a read with no business-rule rejections — more than 1 % would mean the server cannot keep up (time-outs, refused connections). |

"Unexpected failure" = any response that is not HTTP 200, or whose JSON does not contain
`product.id == 1` and a numeric `stock_amount`, or a transport error/time-out (k6 `checks`, custom rate
metric `unexpected_failures`). No failure is *expected* for this read, so every failure counts.

Measurement rules: each run = 10 s ramp to the target VUs (excluded, acts as warm-up) followed by
60 s steady state at the target VUs (measured; requests are tagged `phase:steady`). Each workload runs
twice. The `perf` instance is reset to the golden seeded database before every run. Same build
(Grocy 4.7.1 at the baseline commit), same machine, same PHP/SQLite, same starting data.

## 2. Load test (k6 OSS)

### 2.1 Script, runner and commands

| Item | File |
|---|---|
| k6 script | `tests/team/performance/k6/stock-read.js` — one `ramping-vus` scenario: stage 1 = 10 s ramp 0 → VUS, stage 2 = 60 s steady at VUS. Every request is tagged `phase:ramp` or `phase:steady` from the elapsed scenario time; thresholds (`http_req_duration{phase:steady}` p95, `unexpected_failures{phase:steady}` rate) and the reported numbers use **only the steady stage**. A check validates status 200 + `product.id` + numeric `stock_amount`. |
| Runner | `tests/team/performance/run_k6_runs.py` — restarts `perf` once (same server process for all runs, `XDEBUG_MODE=off`), then for R1…R4: `grocyctl.py reset perf` → k6 with `--summary-export` → console saved → steady-phase p95 / RPS / failure % computed from the export. Writes `environment.json`, `results.json`, `results.md`. |
| Commands | `python -I tests/team/scripts/grocyctl.py up perf 18085` then `python -I tests/team/performance/run_k6_runs.py` (single run: `--only R3`). Direct k6: `k6 run -e VUS=5 -e P95_MS=1500 -e MAX_FAIL=0.01 --summary-export out.json tests/team/performance/k6/stock-read.js`. Env vars: `PERF_BASE_URL`, `K6_BIN`, `PHP_BIN`, `PERF_INSTANCE`, `PERF_EVIDENCE_DIR`. |
| Evidence | `docs/sqe/evidence/area3/performance/k6/` — `R1-1vu-run1 … R4-5vu-run2` `.summary.json` (raw k6 export) and `.console.txt` (full k6 output with a header giving command, exit code and background load), `results.md/json`, `environment.json`, `runner-output.txt`. |

Honesty note: a first attempt (`k6/aborted-attempt-1/`) completed R1 and then crashed in the runner's own
`print()` (Windows console encoding of k6's box-drawing characters). The bug was fixed and **all four runs
were executed again**; only the second attempt is used below. The aborted files are kept unchanged.

### 2.2 Environment (from `environment.json`)

| Item | Value |
|---|---|
| CPU / RAM / OS | Intel Core i7-14700HX, 28 logical CPUs, 15.7 GB RAM, Windows 11 Pro 10.0.26300 |
| PHP / SQLite | PHP 8.5.13 NTS x64 (OPcache on; Xdebug loaded but `xdebug.mode=off` in `php.ini`, runner also sets `XDEBUG_MODE=off`), SQLite 3.53.4 linked into PHP, `journal_mode=delete` |
| Web server | PHP built-in server `php -S 127.0.0.1:18085 -t public`, `MODE=production` — **single process: one request at a time** (`PHP_CLI_SERVER_WORKERS` is not supported on Windows); responses use `Connection: close`, so every request opens a new TCP connection |
| Load generator | k6 v2.4.0 on the same machine over loopback, closed model, no think time |
| Build / data | Grocy 4.7.1, baseline commit; golden seeded DB restored before each run |
| Background load | the PC was shared with the other team members' suites running in parallel; CPU load and process counts were recorded just before each run (table below) |

### 2.3 Results (steady 60 s only)

**Final runs (attempt 3, 2026-11-29 15:28–15:34, machine otherwise idle).** These are the reported results. The raw files are in `docs/sqe/evidence/area3/performance/k6/` (`R1…R4 .summary.json` / `.console.txt`, `results.md/json`, `environment.json`).

| Run | VUs | Steady requests | **Requests/s** | **p95 (ms)** | Median (ms) | Max (ms) | **Unexpected failures** | CPU load before run | Limit p95 / fail | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| R1 | 1 | 4914 | **81.90** | **13.2** | 11.3 | 28.1 | **0 (0.0 %)** | 30 % | ≤ 500 ms / ≤ 0.1 % | PASS |
| R2 | 1 | 4897 | **81.62** | **13.3** | 11.3 | 27.9 | **0 (0.0 %)** | 77 % | ≤ 500 ms / ≤ 0.1 % | PASS |
| R3 | 5 | 5333 | **88.88** | **59.1** | 55.3 | 89.5 | **0 (0.0 %)** | 9 % | ≤ 1500 ms / ≤ 1 % | PASS |
| R4 | 5 | 1519 | **25.32** | **320.0** | 199.2 | 1869.8 | **0 (0.0 %)** | 37 % | ≤ 1500 ms / ≤ 1 % | PASS |

The runs were repeated because they were not comparable. Attempt 2 (`k6/attempt-2-contended-machine/`) ran while the other team suites were using the same PC. Its R1…R4 p95 values of 164 / 122 / 79 / 645 ms and 17.7 / 28.5 / 77.7 / 29.9 req/s are kept unedited as evidence. Attempt 1 (`k6/aborted-attempt-1/`) was aborted.

**Diagnostic run (`k6/diagnostic-R4-after-port-cooldown/`).** R4 was the slow 5-VU run in both attempts, so we tested whether Windows ephemeral-port exhaustion was the cause (every request opens a new TCP connection because of `Connection: close`). We repeated R4 alone after a 10-minute cool-down while sampling the `TIME_WAIT` sockets every 10 s: 14 → 1,699, far below the 16,384 dynamic ports. The run was slow again: 31.08 req/s, p95 209.8 ms, 0 failures. **Hypothesis rejected:** the slow mode is not caused by port exhaustion.

### 2.4 Comparison with the targets and interpretation

* **All runs meet the limits fixed in section 1.2.** 1 VU: p95 13.2 / 13.3 ms (2.7 % of the 500 ms budget). 5 VUs: p95 59.1 / 320.0 ms (4–21 % of 1500 ms), diagnostic 209.8 ms. There was no unexpected failure in 16,663 measured requests (limits 0.1 % / 1 %).
* **1 VU is very stable.** R1 and R2 differ by 0.1 ms p95 and 0.3 req/s, even though R2 started at 77 % background CPU. The service time of this endpoint is about 11 ms (median).
* **5 VUs are bimodal.** R3 ran at 88.9 req/s with p95 59 ms, which is what Little's law predicts for 5 VUs queuing on one worker with an ~11 ms service time: 5 × 11 ≈ 56 ms. R4 and the diagnostic run fell into a slow mode at ~25–31 req/s with a long tail (max 1.9 s). Build, data, script and machine were identical, background CPU does not explain it (R3 9 %, R4 37 %, R2 77 % but fast), and port exhaustion was ruled out. The remaining candidates are on-access antivirus scanning of the SQLite file (each API call writes `api_keys.last_used`, see the observation below) and Windows scheduling of the single PHP process. We did **not** prove either. We report the worst run against the limits and make no capacity claim.
* **Observation (not a defect):** the "read" is not read-only at DB level — `ApiKeyService::IsValidApiKey`
  updates `api_keys.last_used` on every API call, so each GET takes SQLite's write lock. Under a mixed load
  with real purchases this competes with W1/W2 writes; throttling the update (e.g. once per minute) would remove it.
* **Threats to validity:** load generator on the same host; loopback network; Windows + PHP built-in server
  (production would use PHP-FPM behind nginx/Apache with several workers); tiny data set; no think time
  (worst case, not a realistic arrival rate); 60 s windows; shared machine (see above).

## 3. Controlled failure-and-recovery test (W1 purchase, W2 consume)

### 3.1 Design

| Item | Value |
|---|---|
| Runner | pytest 8.4.2 (`tests/team/performance/requirements.txt`, venv `tests/team/performance/.venv`) |
| Files | `tests/team/performance/recovery/conftest.py` (API client, `StorageFault` test double, state snapshots, reset fixture), `test_storage_failure_recovery.py` (5 tests), `pytest.ini` (`xfail_strict = true`) |
| Command | `tests/team/performance/.venv/Scripts/python -m pytest tests/team/performance/recovery -v --junitxml=docs/sqe/evidence/area3/performance/recovery/junit.xml` (Linux: `.venv/bin/python`). Env: `PERF_BASE_URL`, `PERF_DB_PATH`, `PERF_INSTANCE`, `PERF_SKIP_RESET`, `RECOVERY_EVIDENCE_DIR` |
| Dependency made unavailable | the SQLite storage of the `stock` table |
| **Test double** | `StorageFault` — a **fault-injecting stub inside the real database**: temporary triggers `BEFORE INSERT ON stock` (W1) or `BEFORE UPDATE/DELETE ON stock` (W2) that execute `RAISE(ABORT, 'SQE fault injection: storage unavailable')`. Grocy, PDO and SQLite run unchanged; only the storage layer's answer is replaced by the error a full disk, read-only file or I/O error would produce. Because `stock_log` writes are not affected, the fault strikes **after** the booking row and **before** the stock row — "before the write completes". `restore()` drops the triggers (also in the fixture teardown, so a failing test never leaves the fault behind). |
| Second double | a competing connection holding `BEGIN EXCLUSIVE` for 2 s (a transient outage shorter than PDO's 60 s SQLite busy timeout) |
| Oracle | persisted state read directly from SQLite (read-only) plus `GET /api/stock/products/{id}`: `stock` rows, `stock_log` rows, active purchase/consume bookings, orphan bookings (purchase booking whose `stock_id` has no `stock` row), journal net amount vs stock sum |

Per workflow: reset → snapshot *before* → inject fault → normal business request (purchase 3 × *SQE
Keyboard*; consume 2 of 5 × *SQE Mouse*) → snapshot *during* → restore the dependency → retry the identical
request once → snapshot *after*. The **expected** behaviour (atomic failure; one retry gives exactly one
booking) is asserted in `*_is_atomic_and_retry_is_clean`, marked `xfail(strict=True, reason="D-PERF-01 …")`;
the **observed** behaviour is pinned in `*_observed_behaviour`, so a fix or a regression is reported either way.

### 3.2 Result (2026-11-29, `evidence/area3/performance/recovery/pytest-output.txt`: 3 passed, 2 xfailed)

| Test | Outcome | What the persisted state showed |
|---|---|---|
| W1 expected: atomic + clean retry | **XFAIL** (D-PERF-01) | fails at "failed purchase left a stock_log booking" (`runxfail-detail.txt`) |
| W1 observed | PASS | failure → HTTP 400 `SQLSTATE[23000] … storage unavailable`; stock 0, 0 `stock` rows, but **1 orphan purchase booking (+3)**; after restore + retry: stock 3, 1 `stock` row, **2 active purchase bookings** (journal +6 vs stock 3); undoing the orphan (HTTP 204) restores consistency (journal 3 = stock 3) |
| W2 expected: atomic + clean retry | **XFAIL** (D-PERF-01) | fails at "failed consume left a stock_log booking" |
| W2 observed | PASS | failure → HTTP 400; stock stays 5 (row unchanged) but an **orphan consume booking −2** is committed; after retry: stock 3 (correct), **2 consume bookings** (journal net 1 vs stock 3) |
| Transient lock 2 s | PASS | request waited 2.14 s (busy timeout), then HTTP 200; stock 3, exactly 1 purchase booking, no orphan — a short outage is absorbed without a client retry |

**Conclusion.** Grocy recovers the *stock amount* correctly (the failed attempt never changes `stock` and the
retry yields the right final stock), but a booking is **not atomic**: the failed attempt leaves a committed
journal row and the natural client retry duplicates it. The stock journal, spending reports and undo history
of the shared record then disagree with the stock — defect **D-PERF-01** (S2/P1; root cause: no DB
transaction around the `stock_log` + `stock` writes in `StockService::AddProduct/ConsumeProduct`). Manual
recovery is possible by undoing the orphan booking. Short storage outages (lock < 60 s) are tolerated.
