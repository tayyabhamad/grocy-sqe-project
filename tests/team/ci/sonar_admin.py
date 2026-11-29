#!/usr/bin/env python3
"""SonarQube helper used by CI (stdlib only).

  setup   -- install the SQE quality gate (from thresholds.json) as default gate and create the
             complexity side-project whose PHP profile reports every function's cyclomatic complexity.
  report  -- after the analyses, export the metrics, issue breakdown, quality-gate status and
             per-function cyclomatic complexity to build/sonar/sonar-report.{json,md}.
"""
import argparse
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

MAIN_KEY = "grocy-sqe"
CPLX_KEY = "grocy-sqe-complexity"
CPLX_PROFILE = "SQE function complexity"

METRICS = [
    "ncloc", "functions", "classes", "files", "complexity", "cognitive_complexity",
    "duplicated_lines_density", "duplicated_lines", "duplicated_blocks",
    "bugs", "vulnerabilities", "code_smells", "security_hotspots",
    "coverage", "line_coverage", "lines_to_cover", "uncovered_lines",
    "tests", "test_failures", "test_errors",
    "sqale_index", "sqale_debt_ratio", "sqale_rating", "reliability_rating", "security_rating",
    "security_review_rating", "reliability_remediation_effort", "security_remediation_effort",
]


class Sonar:
    def __init__(self, host, auth):
        self.host = host.rstrip("/")
        self.hdr = "Basic " + base64.b64encode(auth.encode()).decode()

    def call(self, method, path, params=None, ok_codes=(200, 204)):
        data = None
        url = self.host + path
        if params and method == "GET":
            url += "?" + urllib.parse.urlencode(params)
        elif params:
            data = urllib.parse.urlencode(params).encode()
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Authorization", self.hdr)
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                raw = r.read()
                return r.status, (json.loads(raw) if raw else {})
        except urllib.error.HTTPError as e:
            raw = e.read().decode(errors="replace")
            if e.code in ok_codes:
                return e.code, {}
            raise SystemExit(f"SonarQube API {method} {path} failed: {e.code} {raw[:500]}")


def setup(s, cfg):
    gate = cfg["sonar_gate"]
    s.call("POST", "/api/qualitygates/create", {"name": gate["name"]})
    for c in gate["conditions"]:
        s.call("POST", "/api/qualitygates/create_condition",
               {"gateName": gate["name"], "metric": c["metric"], "op": c["op"], "error": c["error"]})
    s.call("POST", "/api/qualitygates/set_as_default", {"name": gate["name"]})
    print(f"quality gate '{gate['name']}' installed with {len(gate['conditions'])} condition(s)")

    # Side project: same code, PHP profile = Sonar way + php:S1541 (cyclomatic complexity) with threshold 1,
    # so SonarQube reports the complexity of every PHP function. Not gated; used for the hand-calculation check.
    s.call("POST", "/api/projects/create", {"project": CPLX_KEY, "name": "Grocy SQE function complexity"})
    _, profiles = s.call("GET", "/api/qualityprofiles/search", {"language": "php"})
    builtin = [p for p in profiles["profiles"] if p.get("isBuiltIn")]
    print("built-in PHP profiles:", [p["name"] for p in builtin])
    sonar_way = next((p for p in builtin if p.get("isDefault")), builtin[0])
    _, copied = s.call("POST", "/api/qualityprofiles/copy", {"fromKey": sonar_way["key"], "toName": CPLX_PROFILE})
    s.call("POST", "/api/qualityprofiles/activate_rule",
           {"key": copied["key"], "rule": "php:S1541", "params": "threshold=1"})
    s.call("POST", "/api/qualityprofiles/add_project",
           {"language": "php", "qualityProfile": CPLX_PROFILE, "project": CPLX_KEY})
    print("complexity side-project ready (php:S1541 threshold=1)")


def measures(s, component):
    _, m = s.call("GET", "/api/measures/component", {"component": component, "metricKeys": ",".join(METRICS)})
    return {x["metric"]: x.get("value") for x in m["component"].get("measures", [])}


def issues_breakdown(s):
    out = {}
    for facet in ("types", "severities", "rules"):
        _, r = s.call("GET", "/api/issues/search",
                      {"componentKeys": MAIN_KEY, "facets": facet, "ps": 1, "resolved": "false"})
        for f in r.get("facets", []):
            out[f["property"]] = {v["val"]: v["count"] for v in f["values"]}
    return out


def function_complexity(s):
    rows, page = [], 1
    while True:
        _, r = s.call("GET", "/api/issues/search",
                      {"componentKeys": CPLX_KEY, "rules": "php:S1541", "ps": 500, "p": page})
        for i in r["issues"]:
            m = re.search(r'"?([\w\\]+)"?\D+(\d+)\s+which is greater', i["message"])
            rows.append({"file": i["component"].split(":", 1)[-1], "line": i.get("line"),
                         "function": m.group(1) if m else None,
                         "complexity": int(m.group(2)) if m else None, "message": i["message"]})
        if page * 500 >= r["paging"]["total"]:
            break
        page += 1
    return rows


def name_functions(rows, source="services/StockService.php"):
    """SonarQube's S1541 message does not name the function, so resolve it from the reported line."""
    if not os.path.exists(source):
        return rows
    src = open(source, encoding="utf-8").read().splitlines()
    for r in rows:
        line = (r.get("line") or 1) - 1
        for i in range(line, min(line + 3, len(src))):
            m = re.search(r"function\s+(\w+)", src[i])
            if m:
                r["function"] = m.group(1)
                break
    return rows


def issue_list(s, types):
    _, r = s.call("GET", "/api/issues/search", {"componentKeys": MAIN_KEY, "types": types, "ps": 500, "resolved": "false"})
    return [{"type": i.get("type"), "severity": i.get("severity"), "rule": i.get("rule"),
             "file": i["component"].split(":", 1)[-1], "line": i.get("line"), "message": i.get("message"),
             "effort": i.get("effort")} for i in r.get("issues", [])]


def report(s, outdir):
    os.makedirs(outdir, exist_ok=True)
    _, gate = s.call("GET", "/api/qualitygates/project_status", {"projectKey": MAIN_KEY})
    with urllib.request.urlopen(s.host + "/api/server/version", timeout=30) as v:
        version = v.read().decode().strip()
    data = {
        "server_version": version,
        "project": measures(s, MAIN_KEY),
        "stockservice": measures(s, f"{MAIN_KEY}:services/StockService.php"),
        "issues": issues_breakdown(s),
        "quality_gate": gate.get("projectStatus", {}),
        "bugs_and_vulnerabilities": issue_list(s, "BUG,VULNERABILITY"),
        "code_smells_list": issue_list(s, "CODE_SMELL"),
        "function_complexity_stockservice": name_functions([r for r in function_complexity(s) if r["file"].endswith("services/StockService.php")]),
    }
    with open(os.path.join(outdir, "sonar-report.json"), "w") as f:
        json.dump(data, f, indent=2)
    lines = ["# SonarQube report (generated in CI)", "", "## Project measures", "", "| Metric | Value |", "|---|---|"]
    lines += [f"| {k} | {data['project'].get(k)} |" for k in METRICS]
    lines += ["", "## services/StockService.php", "", "| Metric | Value |", "|---|---|"]
    lines += [f"| {k} | {data['stockservice'].get(k)} |" for k in METRICS]
    lines += ["", "## Quality gate", "", f"Status: **{data['quality_gate'].get('status')}**", "",
              "| Metric | Op | Threshold | Actual | Status |", "|---|---|---|---|---|"]
    for c in data["quality_gate"].get("conditions", []):
        lines.append(f"| {c.get('metricKey')} | {c.get('comparator')} | {c.get('errorThreshold')} | {c.get('actualValue')} | {c.get('status')} |")
    lines += ["", "## Open issues", ""]
    for facet, vals in data["issues"].items():
        if facet == "rules":
            top = sorted(vals.items(), key=lambda kv: -kv[1])[:15]
            lines += [f"Top rules: " + ", ".join(f"{k} ({v})" for k, v in top), ""]
        else:
            lines += [f"{facet}: " + ", ".join(f"{k}={v}" for k, v in vals.items()), ""]
    lines += ["## Bugs and vulnerabilities", "", "| Type | Severity | Rule | File:line | Message |", "|---|---|---|---|---|"]
    for i in data["bugs_and_vulnerabilities"]:
        lines.append(f"| {i['type']} | {i['severity']} | {i['rule']} | {i['file']}:{i['line']} | {i['message']} |")
    lines += ["", "## Code smells", "", "| Severity | Rule | File:line | Message |", "|---|---|---|---|"]
    for i in data["code_smells_list"]:
        lines.append(f"| {i['severity']} | {i['rule']} | {i['file']}:{i['line']} | {i['message']} |")
    lines += [""]
    lines += ["## Cyclomatic complexity per function (StockService.php, rule php:S1541 threshold 1)", "",
              "| Function | Line | Complexity |", "|---|---|---|"]
    for r in sorted(data["function_complexity_stockservice"], key=lambda r: r["line"] or 0):
        lines.append(f"| {r['function']} | {r['line']} | {r['complexity']} |")
    with open(os.path.join(outdir, "sonar-report.md"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", required=True)
    ap.add_argument("--auth", required=True)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("setup")
    p.add_argument("--config", required=True)
    r = sub.add_parser("report")
    r.add_argument("--out", default="build/sonar")
    a = ap.parse_args()
    s = Sonar(a.host, a.auth)
    if a.cmd == "setup":
        setup(s, json.load(open(a.config)))
    else:
        return report(s, a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
