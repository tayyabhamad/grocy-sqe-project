#!/usr/bin/env python3
"""Open-source dependency audit (Area 3b).

    python -I tests/team/security/audit/run_dependency_audit.py

PHP (Composer):  composer show --format=json (inventory), composer audit --format=json (installed
                 packages, packages/ vendor dir) and composer audit --locked (composer.lock).
Front end (yarn): inventory parsed from yarn.lock; `npx --yes yarn@1.22.22 audit --json`;
                 cross-check of every yarn.lock and composer.lock package against the OSV.dev
                 database (open data, https://osv.dev, POST /v1/querybatch) - only package names and
                 versions are sent.
Outputs go to docs/sqe/evidence/area3/security/audit/ (raw JSON + summary.md).

Env: PHP_BIN, COMPOSER_PHAR, NPX_BIN, AUDIT_EVIDENCE_DIR, SKIP_OSV=1, SKIP_YARN_AUDIT=1.
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
TOOLS = os.path.abspath(os.path.join(ROOT, "..", "tools"))
EVID = os.environ.get("AUDIT_EVIDENCE_DIR", os.path.join(ROOT, "docs", "sqe", "evidence", "area3", "security", "audit"))
PHP = os.environ.get("PHP_BIN") or (os.path.join(TOOLS, "php", "php.exe") if os.path.exists(os.path.join(TOOLS, "php", "php.exe")) else "php")
COMPOSER = os.environ.get("COMPOSER_PHAR") or os.path.join(TOOLS, "composer.phar")
NPX = os.environ.get("NPX_BIN") or ("npx.cmd" if os.name == "nt" else "npx")


def run(name, cmd, timeout=600):
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    with open(os.path.join(EVID, f"{name}.cmd.txt"), "w", encoding="utf-8") as f:
        f.write(f"$ {' '.join(cmd)}\n# exit code {p.returncode}\n\n--- stderr ---\n{p.stderr}\n")
    with open(os.path.join(EVID, f"{name}.json"), "w", encoding="utf-8") as f:
        f.write(p.stdout)
    return p


def parse_yarn_lock(path):
    """Return [{name, version, resolved}] from a yarn v1 lockfile."""
    pkgs, cur = [], None
    for line in open(path, encoding="utf-8"):
        if line and not line.startswith(" ") and line.rstrip().endswith(":") and not line.startswith("#"):
            spec = line.rstrip()[:-1].split(",")[0].strip().strip('"')
            name = spec[: spec.rindex("@")] if spec.rindex("@") > 0 else spec
            cur = {"name": name, "version": None, "resolved": None}
            pkgs.append(cur)
        elif cur is not None:
            m = re.match(r'\s+version "([^"]+)"', line)
            if m:
                cur["version"] = m.group(1)
            m = re.match(r'\s+resolved "([^"]+)"', line)
            if m:
                cur["resolved"] = m.group(1)
    uniq = {(p["name"], p["version"]): p for p in pkgs}
    return sorted(uniq.values(), key=lambda p: (p["name"], p["version"] or ""))


def osv_query(queries):
    results = []
    for i in range(0, len(queries), 500):
        body = json.dumps({"queries": queries[i:i + 500]}).encode()
        req = urllib.request.Request("https://api.osv.dev/v1/querybatch", data=body, method="POST",
                                     headers={"Content-Type": "application/json", "User-Agent": "sqe-dependency-audit"})
        with urllib.request.urlopen(req, timeout=120) as r:
            results += json.loads(r.read())["results"]
    return results


def osv_vuln(vid):
    req = urllib.request.Request(f"https://api.osv.dev/v1/vulns/{vid}", headers={"User-Agent": "sqe-dependency-audit"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def fixed_versions(v, name):
    out = []
    for aff in v.get("affected", []):
        if aff.get("package", {}).get("name") != name:
            continue
        for rng in aff.get("ranges", []):
            out += [e["fixed"] for e in rng.get("events", []) if "fixed" in e]
    return sorted(set(out))


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    os.makedirs(EVID, exist_ok=True)
    meta = {"started": dt.datetime.now().isoformat(timespec="seconds")}

    # ---- PHP / Composer
    run("composer-version", [PHP, COMPOSER, "--version", "--no-ansi"])
    show = run("composer-show", [PHP, COMPOSER, "show", "--format=json", "--no-ansi"])
    php_pkgs = [{"name": p["name"], "version": p["version"]} for p in json.loads(show.stdout or "{}").get("installed", [])]
    show_nodev = run("composer-show-no-dev", [PHP, COMPOSER, "show", "--no-dev", "--format=json", "--no-ansi"])
    php_prod = {p["name"] for p in json.loads(show_nodev.stdout or "{}").get("installed", [])}
    audit = run("composer-audit", [PHP, COMPOSER, "audit", "--format=json", "--no-ansi"])
    audit_locked = run("composer-audit-locked", [PHP, COMPOSER, "audit", "--locked", "--format=json", "--no-ansi"])
    meta["composer_audit_exit"] = audit.returncode
    meta["composer_audit_locked_exit"] = audit_locked.returncode
    try:
        ca = json.loads(audit.stdout)
    except ValueError:
        ca = {"parse_error": audit.stdout[:500]}

    # ---- Front end / yarn
    js_pkgs = parse_yarn_lock(os.path.join(ROOT, "yarn.lock"))
    json.dump(js_pkgs, open(os.path.join(EVID, "yarn-lock-packages.json"), "w"), indent=2)
    if os.environ.get("SKIP_YARN_AUDIT") != "1":
        ya = run("yarn-audit", [NPX, "--yes", "yarn@1.22.22", "audit", "--json", "--groups", "dependencies"], timeout=900)
        meta["yarn_audit_exit"] = ya.returncode
        meta["yarn_audit_stderr_head"] = ya.stderr.strip()[:400]
        yarn_adv, yarn_summary = [], None
        for line in ya.stdout.splitlines():
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if ev.get("type") == "auditAdvisory":
                a = ev["data"]["advisory"]
                yarn_adv.append({"module": a["module_name"], "severity": a["severity"], "ghsa": a.get("github_advisory_id"),
                                 "cves": a.get("cves"), "vulnerable": a.get("vulnerable_versions"), "patched": a.get("patched_versions"),
                                 "paths": sorted({p for f in a.get("findings", []) for p in f.get("paths", [])}),
                                 "versions": sorted({f["version"] for f in a.get("findings", [])}), "cvss": (a.get("cvss") or {}).get("score")})
            elif ev.get("type") == "auditSummary":
                yarn_summary = ev["data"]
        meta["yarn_audit_summary"] = yarn_summary
        # yarn emits one auditAdvisory event per resolution path; keep one entry per advisory id
        meta["yarn_audit_advisory_events"] = len(yarn_adv)
        meta["yarn_audit_advisories"] = list({(a["module"], a["ghsa"]): a for a in yarn_adv}.values())

    # ---- OSV cross-check (both ecosystems)
    findings = []
    if os.environ.get("SKIP_OSV") != "1":
        queries = [{"package": {"name": p["name"], "ecosystem": "npm"}, "version": p["version"]} for p in js_pkgs if p["version"]]
        queries += [{"package": {"name": p["name"], "ecosystem": "Packagist"}, "version": p["version"].lstrip("v")}
                    for p in php_pkgs if not p["version"].startswith("dev-")]
        res = osv_query(queries)
        details = {}
        for q, r in zip(queries, res):
            for v in r.get("vulns", []) or []:
                vid = v["id"]
                if vid not in details:
                    details[vid] = osv_vuln(vid)
                d = details[vid]
                sev = (d.get("database_specific") or {}).get("severity") or ", ".join(s.get("score", "") for s in d.get("severity", []))
                findings.append({"ecosystem": q["package"]["ecosystem"], "package": q["package"]["name"], "version": q["version"],
                                 "id": vid, "aliases": d.get("aliases", []), "severity": sev, "summary": d.get("summary", ""),
                                 "fixed_in": fixed_versions(d, q["package"]["name"]), "published": d.get("published")})
        json.dump({"queried": len(queries), "findings": findings}, open(os.path.join(EVID, "osv-findings.json"), "w"), indent=2)
        meta["osv_packages_queried"] = len(queries)

    meta["finished"] = dt.datetime.now().isoformat(timespec="seconds")
    json.dump(meta, open(os.path.join(EVID, "run-meta.json"), "w"), indent=2)

    # ---- summary table
    lines = ["# Dependency audit summary (generated by tests/team/security/audit/run_dependency_audit.py)", "",
             f"Run {meta['started']} - {meta['finished']}.", "",
             f"* PHP packages installed (composer show): **{len(php_pkgs)}** ({len(php_prod)} runtime, {len(php_pkgs) - len(php_prod)} require-dev test tooling); composer audit exit code {meta['composer_audit_exit']} "
             f"(installed), {meta['composer_audit_locked_exit']} (--locked).",
             f"* composer audit advisories: {sum(len(v) for v in (ca.get('advisories') or {}).values()) if isinstance(ca.get('advisories'), dict) else ca.get('advisories')}; "
             f"abandoned packages: {', '.join(k + ' -> ' + str(v) for k, v in (ca.get('abandoned') or {}).items()) or 'none'}.",
             f"* Front-end packages in yarn.lock: **{len(js_pkgs)}**; yarn audit exit code {meta.get('yarn_audit_exit', 'skipped')} "
             f"(bitmask: 4 = moderate found); yarn summary: {json.dumps((meta.get('yarn_audit_summary') or {}).get('vulnerabilities'))}, "
             f"dependencies counted by yarn: {(meta.get('yarn_audit_summary') or {}).get('totalDependencies')}; "
             f"{meta.get('yarn_audit_advisory_events', 0)} advisory events = {len(meta.get('yarn_audit_advisories', []))} distinct advisory(ies).",
             *[f"  * yarn advisory: `{a['module']}` {', '.join(a['versions'])} - {a['ghsa']} {a['cves']} {a['severity']} (CVSS {a['cvss']}), vulnerable {a['vulnerable']}, patched {a['patched']}; paths: {'; '.join(a['paths'])}"
               for a in meta.get('yarn_audit_advisories', [])],
             f"* OSV.dev cross-check: {meta.get('osv_packages_queried', 'skipped')} package versions queried, {len(findings)} vulnerability matches.", "",
             "| Ecosystem | Package | Version | Advisory | Aliases | Severity | Fixed in | Summary |", "|---|---|---|---|---|---|---|---|"]
    for f in sorted(findings, key=lambda x: (x["ecosystem"], x["package"], x["id"])):
        lines.append(f"| {f['ecosystem']} | {f['package']} | {f['version']} | {f['id']} | {', '.join(f['aliases'])} | {f['severity']} | "
                     f"{', '.join(f['fixed_in']) or '—'} | {f['summary'].replace('|', '/')} |")
    lines += ["", "## Verified inventory", "", "PHP (composer show):", "",
              ", ".join(f"`{p['name']}` {p['version']}" for p in php_pkgs), "", "Front end (yarn.lock):", "",
              ", ".join(f"`{p['name']}` {p['version']}" for p in js_pkgs)]
    open(os.path.join(EVID, "summary.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines[:12 + len(findings)]))


if __name__ == "__main__":
    main()
