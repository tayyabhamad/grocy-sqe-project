# Area 2 in CI (GitHub Actions, Linux)

Nothing in the Area 2 code is Windows-specific. The base URL and instance name come from environment variables
(`support/client.py`), and paths are built with `pathlib` relative to the test files.

| Variable | Default | Meaning |
|---|---|---|
| `GROCY_API_BASE_URL` | `http://127.0.0.1:18081` | instance under test |
| `GROCY_API_INSTANCE` | `api` | grocyctl instance whose golden DB is restored before every test |
| `GROCY_API_RESET` | `grocyctl` | `none` disables the reset (only for a remote instance; most state checks then become unreliable) |
| `SQE_SPEC`, `SQE_TEST_DATA` | the committed spec / `generated/test_data.json` | used by the regeneration demo |
| `SQE_RESULTS_DIR` | `tests/team/api/test-results` | where api-calls.json / case-results.json / case-log.json are written |

## Steps (to paste into the team workflow)

```yaml
      # PHP 8.5 + composer install + yarn install are done by the shared setup steps (docs/sqe/01-setup.md)
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - name: Area 2 - install test dependencies
        run: |
          python -m venv tests/team/api/.venv
          tests/team/api/.venv/bin/python -m pip install -r tests/team/api/requirements.txt
      - name: Area 2 - start the api instance (create, seed, golden snapshot)
        run: python -I tests/team/scripts/grocyctl.py up api 18081
      - name: Area 2 - generated data must match the spec
        run: tests/team/api/.venv/bin/python tests/team/api/generator/generate.py --check
      - name: Area 2 - API & integration tests
        env:
          GROCY_API_BASE_URL: http://127.0.0.1:18081
          GROCY_API_INSTANCE: api
        run: |
          tests/team/api/.venv/bin/python -m pytest tests/team/api -q -p no:cacheprovider \
            --junitxml=tests/team/api/test-results/junit.xml \
            --html=tests/team/api/test-results/report.html --self-contained-html
      - name: Area 2 - coverage table
        if: always()
        run: tests/team/api/.venv/bin/python tests/team/api/tools/api_coverage.py --out tests/team/api/test-results/api-coverage.md
      - uses: actions/upload-artifact@v4
        if: always()
        with: { name: area2-api-results, path: tests/team/api/test-results/ }
      - name: Area 2 - stop instance
        if: always()
        run: python -I tests/team/scripts/grocyctl.py stop api
```

The single command, for CI or locally (it also writes the evidence folder):

```bash
python tests/team/api/tools/run_area2.py --evidence tests/team/api/test-results/ci   # any Python that has the requirements
```

Exit code: pytest's exit code. Exit 3 means the instance is not reachable (`pytest.exit` in `tests/api/conftest.py`).
The run takes about 4 minutes, because every one of ~370 tests restores the golden DB and reads the shared record
back several times.

## Why known defects are `xfail(strict=True)` and not plain failures

* The suite must be **green** in CI so that a red build means a *new* problem (regression or broken environment), not
  the 16 defects we already reported.
* The defects stay **visible**. Every one is listed with its defect ID in the `-rA` summary ("XFAIL … D-A2-08: …"), in
  `junit.xml` (as skipped with the reason) and in `api-coverage.md` (the "known-defect xfail" column).
* `strict=True` means a test that unexpectedly **passes** (XPASS) fails the build. When a defect is fixed, the build
  goes red until someone removes the marker and closes the defect, so the register (`known_defects.yaml`) cannot go
  stale. A unit test (`test_known_defect_patterns_all_match_something`) also fails if a register entry matches no test.
* We do not use `skip`, because skipped tests do not execute. An xfail test still executes all the way, including the
  read-back of the shared record, so its evidence (`case-log.json`) is produced on every run.
