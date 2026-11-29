#!/usr/bin/env python3
"""Runs the four k6 measurement runs of Area 3b and writes the raw evidence + a results table.

    python -I tests/team/performance/run_k6_runs.py            # all 4 runs (1 VU x2, 5 VUs x2)
    python -I tests/team/performance/run_k6_runs.py --only R1   # a single run

For every run: reset the perf instance to the golden seeded DB, run k6 with --summary-export,
save console output, then derive steady-phase p95 / requests per second / unexpected-failure %.

Env: K6_BIN, PHP_BIN, PERF_BASE_URL (http://127.0.0.1:18085), PERF_PORT (18085), PERF_INSTANCE (perf),
     PERF_EVIDENCE_DIR, PERF_NO_RESTART=1 (do not restart the server before the first run).
"""
import argparse
import datetime as dt
import json
import os
import platform
import re
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
TOOLS = os.path.abspath(os.path.join(ROOT, "..", "tools"))
SCRIPT = os.path.join(ROOT, "tests", "team", "performance", "k6", "stock-read.js")
GROCYCTL = os.path.join(ROOT, "tests", "team", "scripts", "grocyctl.py")
EVID = os.environ.get("PERF_EVIDENCE_DIR", os.path.join(ROOT, "docs", "sqe", "evidence", "area3", "performance", "k6"))
PORT = int(os.environ.get("PERF_PORT", "18085"))
BASE_URL = os.environ.get("PERF_BASE_URL", f"http://127.0.0.1:{PORT}")
INSTANCE = os.environ.get("PERF_INSTANCE", "perf")
RAMP_S, STEADY_S = 10, 60

# Limits fixed in docs/sqe/area3/performance.md section 1.2 BEFORE the first run.
RUNS = [
    {"id": "R1", "label": "R1-1vu-run1", "vus": 1, "p95_ms": 500, "max_fail": 0.001},
    {"id": "R2", "label": "R2-1vu-run2", "vus": 1, "p95_ms": 500, "max_fail": 0.001},
    {"id": "R3", "label": "R3-5vu-run1", "vus": 5, "p95_ms": 1500, "max_fail": 0.01},
    {"id": "R4", "label": "R4-5vu-run2", "vus": 5, "p95_ms": 1500, "max_fail": 0.01},
]


def k6_bin():
    if os.environ.get("K6_BIN"):
        return os.environ["K6_BIN"]
    local = os.path.join(TOOLS, "k6.exe")
    return local if os.path.exists(local) else "k6"


def php_bin():
    if os.environ.get("PHP_BIN"):
        return os.environ["PHP_BIN"]
    local = os.path.join(TOOLS, "php", "php.exe")
    return local if os.path.exists(local) else "php"


def out(cmd, **kw):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=120, **kw).stdout.strip()
    except Exception as ex:  # environment detail only
        return f"<unavailable: {ex}>"


def environment():
    env = {"captured_at": dt.datetime.now().isoformat(timespec="seconds"), "os": platform.platform(),
           "python": platform.python_version(), "logical_cpus": os.cpu_count()}
    if os.name == "nt":
        env["cpu"] = out(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"])
        ram = out(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory"])
        env["ram_gb"] = round(int(ram) / 1024 ** 3, 1) if ram.isdigit() else ram
    else:
        cpuinfo = open("/proc/cpuinfo").read() if os.path.exists("/proc/cpuinfo") else ""
        m = re.search(r"model name\s*:\s*(.*)", cpuinfo)
        env["cpu"] = m.group(1) if m else platform.processor()
        meminfo = open("/proc/meminfo").read() if os.path.exists("/proc/meminfo") else ""
        m = re.search(r"MemTotal:\s*(\d+)", meminfo)
        env["ram_gb"] = round(int(m.group(1)) / 1024 ** 2, 1) if m else None
    env["php"] = out([php_bin(), "-v"]).splitlines()[0] if out([php_bin(), "-v"]) else None
    env["sqlite_linked_into_php"] = out([php_bin(), "-r", "echo SQLite3::version()['versionString'];"])
    env["xdebug_mode"] = out([php_bin(), "-r", "echo extension_loaded('xdebug') ? 'loaded, enabled modes: ' . (implode(',', xdebug_info('mode')) ?: 'none (off)') : 'not loaded';"])
    env["opcache_enable"] = out([php_bin(), "-r", "echo ini_get('opcache.enable');"])
    env["k6"] = out([k6_bin(), "version"])
    env["grocy_version"] = json.load(open(os.path.join(ROOT, "version.json")))["Version"]
    env["server"] = (f"PHP built-in web server (php -S 127.0.0.1:{PORT} -t public), MODE=production; "
                     "single process - requests are handled one at a time on Windows (PHP_CLI_SERVER_WORKERS unsupported)")
    env["database"] = "SQLite file instances/%s/grocy.db, journal_mode=delete" % INSTANCE
    env["load_generator"] = "k6 on the same machine (loopback), closed model, no think time"
    return env


def background_load():
    """Machine load just before a run (other team suites may run in parallel on the same PC)."""
    if os.name == "nt":
        cpu = out(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average"])
        procs = out(["powershell", "-NoProfile", "-Command",
                     "Get-Process php,node,chrome,java -ErrorAction SilentlyContinue | Group-Object ProcessName | ForEach-Object { $_.Name + '=' + $_.Count }"])
        return {"cpu_load_percent": cpu, "processes": " ".join(procs.split())}
    return {"loadavg_1_5_15": os.getloadavg() if hasattr(os, "getloadavg") else None}


def grocyctl(*args, extra_env=None):
    e = dict(os.environ, **(extra_env or {}))
    subprocess.run([sys.executable, "-I", GROCYCTL, *args], check=True, cwd=ROOT, env=e,
                   stdout=subprocess.DEVNULL if args[0] == "up" else None)


def wait_ready():
    for _ in range(60):
        try:
            with urllib.request.urlopen(BASE_URL + "/login", timeout=5) as r:
                if r.status == 200:
                    return
        except Exception:
            time.sleep(0.5)
    raise SystemExit(f"Grocy not reachable at {BASE_URL}")


def parse(summary_path, run):
    m = json.load(open(summary_path))["metrics"]
    dur = m.get("http_req_duration{phase:steady}", {})
    fail = m.get("unexpected_failures{phase:steady}", {"passes": 0, "fails": 0})
    count = m.get("steady_requests", {}).get("count", 0)
    n_fail, n_ok = fail.get("passes", 0), fail.get("fails", 0)
    total = n_fail + n_ok
    fail_pct = 100.0 * n_fail / total if total else None
    p95 = dur.get("p(95)")
    return {
        "run": run["label"], "vus": run["vus"], "steady_seconds": STEADY_S, "steady_requests": count,
        "rps": round(count / STEADY_S, 2), "p95_ms": round(p95, 1) if p95 is not None else None,
        "p90_ms": round(dur.get("p(90)", 0), 1), "median_ms": round(dur.get("med", 0), 1),
        "avg_ms": round(dur.get("avg", 0), 1), "max_ms": round(dur.get("max", 0), 1),
        "unexpected_failures": n_fail, "unexpected_failure_pct": round(fail_pct, 3) if fail_pct is not None else None,
        "limit_p95_ms": run["p95_ms"], "limit_fail_pct": run["max_fail"] * 100,
        "p95_within_limit": p95 is not None and p95 <= run["p95_ms"],
        "fail_within_limit": fail_pct is not None and fail_pct <= run["max_fail"] * 100,
    }


def write_table(results, env):
    lines = ["# k6 results — GET /api/stock/products/1 (generated by tests/team/performance/run_k6_runs.py)", "",
             f"Environment: {env.get('cpu')} ({env.get('logical_cpus')} logical CPUs), {env.get('ram_gb')} GB RAM, {env.get('os')}; "
             f"{env.get('php')}; SQLite {env.get('sqlite_linked_into_php')}; {env.get('k6')}; Grocy {env.get('grocy_version')}; "
             f"xdebug.mode={env.get('xdebug_mode')}. {env.get('server')}.", "",
             f"Each run: {RAMP_S} s ramp (excluded) + {STEADY_S} s steady state at the target VUs (measured, tag phase=steady); "
             "perf instance reset to the golden DB before the run.", "",
             "| Run | VUs | Steady requests | Requests/s | p95 (ms) | Median (ms) | Max (ms) | Unexpected failures | p95 limit | Fail limit | Verdict |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        verdict = "PASS" if r["p95_within_limit"] and r["fail_within_limit"] else "FAIL"
        lines.append(f"| {r['run']} | {r['vus']} | {r['steady_requests']} | {r['rps']} | {r['p95_ms']} | {r['median_ms']} | {r['max_ms']} | "
                     f"{r['unexpected_failures']} ({r['unexpected_failure_pct']} %) | ≤ {r['limit_p95_ms']} ms | ≤ {r['limit_fail_pct']:g} % | {verdict} |")
    lines += ["", "Raw files per run: `<run>.summary.json` (k6 --summary-export), `<run>.console.txt` (full k6 console output)."]
    open(os.path.join(EVID, "results.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")


def main():
    for stream in (sys.stdout, sys.stderr):  # k6 prints box-drawing characters
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="run id, e.g. R1")
    a = ap.parse_args()
    os.makedirs(EVID, exist_ok=True)
    env = environment()
    json.dump(env, open(os.path.join(EVID, "environment.json"), "w"), indent=2)
    print(json.dumps(env, indent=2))
    if os.environ.get("PERF_NO_RESTART") != "1":
        # Restart once so every run uses the same freshly started server process and settings.
        grocyctl("up", INSTANCE, str(PORT), extra_env={"XDEBUG_MODE": "off"})
    results_path = os.path.join(EVID, "results.json")
    results = json.load(open(results_path)) if (a.only and os.path.exists(results_path)) else []
    for run in RUNS:
        if a.only and run["id"] != a.only:
            continue
        grocyctl("reset", INSTANCE)
        wait_ready()
        time.sleep(2)
        summary = os.path.join(EVID, f"{run['label']}.summary.json")
        console = os.path.join(EVID, f"{run['label']}.console.txt")
        cmd = [k6_bin(), "run", "--summary-mode", "full", "--summary-export", summary,
               "-e", f"BASE_URL={BASE_URL}", "-e", f"VUS={run['vus']}", "-e", f"RAMP_S={RAMP_S}", "-e", f"STEADY_S={STEADY_S}",
               "-e", f"P95_MS={run['p95_ms']}", "-e", f"MAX_FAIL={run['max_fail']}", "-e", f"RUN_LABEL={run['label']}", SCRIPT]
        load = background_load()
        started = dt.datetime.now().isoformat(timespec="seconds")
        print(f"\n=== {run['label']} ({run['vus']} VU) started {started}\n$ {' '.join(cmd)}", flush=True)
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=ROOT)
        with open(console, "w", encoding="utf-8") as f:
            f.write(f"# started {started}\n# command: {' '.join(cmd)}\n# exit code: {p.returncode} (99 = a threshold was crossed)\n# background load before run: {json.dumps(load)}\n\n")
            f.write(p.stdout)
            f.write(p.stderr)
        print(p.stdout[-2500:])
        r = parse(summary, run)
        r.update({"started": started, "k6_exit_code": p.returncode, "background_load_before": load})
        results = [x for x in results if x["run"] != r["run"]] + [r]
        print(json.dumps(r, indent=2))
    results.sort(key=lambda x: x["run"])
    json.dump(results, open(results_path, "w"), indent=2)
    write_table(results, env)
    grocyctl("reset", INSTANCE)


if __name__ == "__main__":
    main()
