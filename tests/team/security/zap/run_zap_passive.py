#!/usr/bin/env python3
"""OWASP ZAP passive scan of W1/W2 traffic (Area 3b). No spider, no active scan.

    python -I tests/team/security/zap/run_zap_passive.py

1. starts ZAP 2.17 headless as an HTTP proxy (-daemon -silent, API key disabled, bound to 127.0.0.1),
   sets ZAP mode "safe" (ZAP itself then refuses potentially dangerous actions such as active scans);
2. resets the `sec` Grocy instance and runs the Playwright project `zap-workflows` through the proxy
   (Chromium needs --proxy-bypass-list=<-loopback> to proxy 127.0.0.1 traffic);
3. waits until the passive-scan queue is empty;
4. exports alerts (JSON via the ZAP API), alert summary, URL list, message count, the list of
   passive rules, proof that no active scan exists, and an HTML report; shuts ZAP down.

Env: JAVA_BIN, ZAP_DIR (default ../tools/ZAP_2.17.0), ZAP_PORT (8090), ZAP_HOME_DIR, SEC_BASE_URL,
     SEC_INSTANCE (sec), SEC_EVIDENCE_DIR, NPX_BIN.
"""
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
TEAM = os.path.join(ROOT, "tests", "team")
ZAP_DIR = os.environ.get("ZAP_DIR", os.path.abspath(os.path.join(ROOT, "..", "tools", "ZAP_2.17.0")))
ZAP_PORT = int(os.environ.get("ZAP_PORT", "8090"))
ZAP = f"http://127.0.0.1:{ZAP_PORT}"
ZAP_HOME = os.environ.get("ZAP_HOME_DIR", os.path.join(os.path.dirname(__file__), ".zap-home"))
TARGET = os.environ.get("SEC_BASE_URL", "http://127.0.0.1:18084").rstrip("/")
INSTANCE = os.environ.get("SEC_INSTANCE", "sec")
EVID = os.path.join(os.environ.get("SEC_EVIDENCE_DIR", os.path.join(ROOT, "docs", "sqe", "evidence", "area3", "security")), "zap")
RISK_ORDER = {"High": 0, "Medium": 1, "Low": 2, "Informational": 3}


def zap(path, **params):
    url = f"{ZAP}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=120) as r:
        raw = r.read()
    return json.loads(raw) if path.startswith("/JSON/") else raw


def save(name, obj):
    p = os.path.join(EVID, name)
    if isinstance(obj, (bytes, bytearray)):
        open(p, "wb").write(obj)
    else:
        json.dump(obj, open(p, "w", encoding="utf-8"), indent=2)
    return p


def start_zap(log):
    jar = next(f for f in os.listdir(ZAP_DIR) if f.startswith("zap-") and f.endswith(".jar"))
    java = os.environ.get("JAVA_BIN") or shutil.which("java") or "java"
    os.makedirs(ZAP_HOME, exist_ok=True)
    cmd = [java, "-Xmx1g", "-jar", os.path.join(ZAP_DIR, jar), "-daemon", "-silent", "-host", "127.0.0.1",
           "-port", str(ZAP_PORT), "-dir", ZAP_HOME, "-config", "api.disablekey=true",
           "-config", "api.addrs.addr.name=127.0.0.1", "-config", "api.addrs.addr.regex=false"]
    log.write(f"$ {' '.join(cmd)}\n")
    proc = subprocess.Popen(cmd, cwd=ZAP_DIR, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(180):
        try:
            return proc, zap("/JSON/core/view/version/")["version"]
        except Exception:
            time.sleep(1)
    proc.kill()
    raise SystemExit("ZAP did not start within 180 s")


def main():
    os.makedirs(EVID, exist_ok=True)
    log = open(os.path.join(EVID, "zap-run.log"), "w", encoding="utf-8")
    started = dt.datetime.now().isoformat(timespec="seconds")
    proc, version = start_zap(log)
    print(f"ZAP {version} up on {ZAP}")
    try:
        zap("/JSON/core/action/setMode/", mode="safe")
        zap("/JSON/pscan/action/enableAllScanners/")
        meta = {"started": started, "zap_version": version, "mode": zap("/JSON/core/view/mode/")["mode"],
                "target": TARGET, "proxy": ZAP, "active_scans_before": zap("/JSON/ascan/view/scans/")}
        save("passive-rules.json", zap("/JSON/pscan/view/scanners/"))

        subprocess.run([sys.executable, "-I", os.path.join(TEAM, "scripts", "grocyctl.py"), "reset", INSTANCE], check=True, cwd=ROOT)
        npx = os.environ.get("NPX_BIN") or ("npx.cmd" if os.name == "nt" else "npx")
        env = dict(os.environ, ZAP_PROXY=ZAP, SEC_SKIP_RESET="1", SEC_BASE_URL=TARGET)
        pw = subprocess.run([npx, "playwright", "test", "-c", "security/playwright.config.ts", "--project=zap-workflows",
                             "--reporter=list"], cwd=TEAM, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        open(os.path.join(EVID, "playwright-zap-workflows.txt"), "w", encoding="utf-8").write(pw.stdout + pw.stderr)
        print(pw.stdout[-1500:])
        meta["playwright_exit_code"] = pw.returncode

        for _ in range(300):
            left = int(zap("/JSON/pscan/view/recordsToScan/")["recordsToScan"])
            if left == 0:
                break
            time.sleep(1)
        meta["records_to_scan_at_export"] = left
        meta["messages_for_target"] = int(zap("/JSON/core/view/numberOfMessages/", baseurl=TARGET)["numberOfMessages"])
        meta["active_scans_after"] = zap("/JSON/ascan/view/scans/")
        meta["finished"] = dt.datetime.now().isoformat(timespec="seconds")

        alerts = zap("/JSON/core/view/alerts/", baseurl=TARGET, start=0, count=100000)["alerts"]
        save("alerts.json", alerts)
        save("alerts-summary.json", zap("/JSON/alert/view/alertsSummary/", baseurl=TARGET))
        save("urls.json", zap("/JSON/core/view/urls/", baseurl=TARGET))
        try:
            zap("/JSON/reports/action/generate/", title="Grocy SQE - ZAP passive scan (W1/W2 traffic)",
                template="traditional-html", reportDir=EVID, reportFileName="zap-passive-report.html", sites=TARGET)
            meta["html_report"] = "zap-passive-report.html (reports add-on, traditional-html)"
        except Exception as ex:
            save("zap-passive-report.html", zap("/OTHER/core/other/htmlreport/"))
            meta["html_report"] = f"zap-passive-report.html (core htmlreport; reports add-on failed: {ex})"
        save("run-meta.json", meta)

        # Grouped table (one line per alert type) for the security report.
        groups = {}
        for a in alerts:
            g = groups.setdefault((a["alert"], a["risk"]), {"count": 0, "confidence": a["confidence"], "cwe": a.get("cweid"),
                                                            "wasc": a.get("wascid"), "plugin": a.get("pluginId"), "urls": []})
            g["count"] += 1
            if len(g["urls"]) < 3 and a["url"] not in g["urls"]:
                g["urls"].append(a["url"])
        rows = sorted(groups.items(), key=lambda kv: (RISK_ORDER.get(kv[0][1], 9), kv[0][0]))
        lines = ["# ZAP passive-scan alerts (generated by tests/team/security/zap/run_zap_passive.py)", "",
                 f"ZAP {version}, mode `{meta['mode']}`, target {TARGET}, {meta['messages_for_target']} proxied messages, "
                 f"passive queue left at export: {left}, active scans: {len(meta['active_scans_after'].get('scans', []))}. "
                 f"{len(alerts)} alert instances in {len(rows)} alert types.", "",
                 "| Risk | Alert | Instances | Confidence | CWE | Plugin | Example URLs |", "|---|---|---|---|---|---|---|"]
        for (name, risk), g in rows:
            lines.append(f"| {risk} | {name} | {g['count']} | {g['confidence']} | {g['cwe']} | {g['plugin']} | {'<br>'.join(g['urls'])} |")
        open(os.path.join(EVID, "alerts-table.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print("\n".join(lines))
    finally:
        try:
            zap("/JSON/core/action/shutdown/")
        except Exception:
            pass
        try:
            proc.wait(timeout=60)
        except Exception:
            proc.kill()
        log.close()


if __name__ == "__main__":
    main()
