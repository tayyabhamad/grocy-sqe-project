#!/usr/bin/env python3
"""One command for Area 2: (re)generate -> run all API tests -> measure coverage -> save evidence.

    python tests/team/api/tools/run_area2.py                                  # full run, evidence -> docs/sqe/evidence/area2/run-latest
    python tests/team/api/tools/run_area2.py --evidence docs/sqe/evidence/area2/run-final --coverage-doc docs/sqe/area2/api-coverage.md
    python tests/team/api/tools/run_area2.py --spec my-changed-spec.yaml --only-generated --evidence /tmp/x

Environment: GROCY_API_BASE_URL / GROCY_API_INSTANCE as for the tests; the instance must be up
(python -I tests/team/scripts/grocyctl.py up api 18081). Uses the Python that runs this script.
Exit code = pytest's exit code.
"""
import argparse
import os
import pathlib
import shutil
import subprocess
import sys

API_DIR = pathlib.Path(__file__).resolve().parents[1]
REPO = API_DIR.parents[2]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", default=str(API_DIR / "openapi" / "stock-workflows.openapi.yaml"))
    ap.add_argument("--data", default=None, help="generated data file (default: generated/test_data.json for the default spec)")
    ap.add_argument("--evidence", default=str(REPO / "docs" / "sqe" / "evidence" / "area2" / "run-latest"))
    ap.add_argument("--coverage-doc", default=None, help="also write the coverage markdown here")
    ap.add_argument("--only-generated", action="store_true", help="run only the generated-data tests")
    ap.add_argument("--label", default="")
    a = ap.parse_args(argv)
    ev = pathlib.Path(a.evidence)
    ev.mkdir(parents=True, exist_ok=True)
    data = pathlib.Path(a.data) if a.data else (API_DIR / "generated" / "test_data.json"
                                                 if pathlib.Path(a.spec).resolve() == (API_DIR / "openapi" / "stock-workflows.openapi.yaml").resolve()
                                                 else ev / "test_data.json")
    py = sys.executable
    gen = subprocess.run([py, str(API_DIR / "generator" / "generate.py"), "--spec", a.spec, "--out", str(data)],
                         capture_output=True, text=True)
    print(gen.stdout.strip(), gen.stderr.strip())
    if gen.returncode:
        return gen.returncode
    results = ev / "test-results"
    env = dict(os.environ, SQE_SPEC=str(pathlib.Path(a.spec).resolve()), SQE_TEST_DATA=str(data.resolve()),
               SQE_RESULTS_DIR=str(results.resolve()))
    target = str(API_DIR / "tests" / "api" / "test_generated_cases.py") if a.only_generated else str(API_DIR)
    cmd = [py, "-m", "pytest", target, "-p", "no:cacheprovider", "-rA", "--tb=short",
           f"--junitxml={ev / 'junit.xml'}", f"--html={ev / 'report.html'}", "--self-contained-html"]
    print("$", " ".join(cmd))
    with open(ev / "console.log", "w", encoding="utf-8") as log:
        proc = subprocess.Popen(cmd, cwd=REPO, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                encoding="utf-8", errors="replace")
        for line in proc.stdout:
            log.write(line)
            if line.startswith(("FAILED", "XPASS", "ERROR")) or " passed" in line or " failed" in line:
                print(line, end="")
        rc = proc.wait()
    cov_args = [py, str(API_DIR / "tools" / "api_coverage.py"), "--results", str(results),
                "--out", str(ev / "api-coverage.md"), "--json", str(ev / "api-coverage.json"), "--label", a.label]
    cov_env = dict(env)
    c = subprocess.run(cov_args, env=cov_env, capture_output=True, text=True)
    print(c.stdout, c.stderr)
    if a.coverage_doc and c.returncode == 0:
        shutil.copy(ev / "api-coverage.md", a.coverage_doc)
    shutil.copy(data, ev / "test_data.used.json")
    print(f"evidence -> {ev}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
