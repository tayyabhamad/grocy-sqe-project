#!/usr/bin/env python3
"""Create one GitHub Issue per consolidated defect (docs/sqe/defects/defects.json) with labels.

    python -I docs/sqe/tools/file_issues.py            # creates missing issues, writes docs/sqe/defects/issues.json
Requires the GitHub CLI (gh) logged in with access to the repository. Idempotent: defects already
listed in issues.json are skipped.
"""
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
REPO = "tayyabhamad/grocy-sqe-project"
BLOB = f"https://github.com/{REPO}/blob/main/"
SEV = {"S1": "severity:S1-critical", "S2": "severity:S2-major", "S3": "severity:S3-minor", "S4": "severity:S4-trivial"}
PRI = {"P1": "priority:P1-high", "P2": "priority:P2-medium", "P3": "priority:P3-low"}
AREA = {"1-whitebox-ci": "area:1-whitebox-ci", "2-api": "area:2-api", "3-ux-sec-perf": "area:3-ux-sec-perf", "e2e": "area:e2e"}


def absolutise(body):
    return re.sub(r"\]\((?!https?:|#)([^)\s]+)\)", lambda m: f"]({BLOB}{m.group(1).lstrip('./')})", body)


def main():
    defects = json.load(open(os.path.join(ROOT, "docs", "sqe", "defects", "defects.json"), encoding="utf-8"))
    out_path = os.path.join(ROOT, "docs", "sqe", "defects", "issues.json")
    done = json.load(open(out_path)) if os.path.exists(out_path) else {}
    for d in defects:
        if d["id"] in done:
            continue
        labels = ["defect", SEV[d["severity"]], PRI[d["priority"]], f"category:{d['category']}",
                  f"triage:{d['triage']}", f"status:{d['status'] if d['status'] != 'in-progress' else 'in-progress'}",
                  AREA[d["area"]]]
        title = f"[{d['id']}] {d['title']}"
        body = absolutise(d["body"]) + f"\n\n---\nConsolidated defect log: {BLOB}docs/sqe/defects/defect-log.md"
        cmd = ["gh", "issue", "create", "--repo", REPO, "--title", title, "--body", body]
        for l in labels:
            cmd += ["--label", l]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        if r.returncode != 0:
            print("FAILED", d["id"], r.stderr.strip())
            return 1
        url = r.stdout.strip().splitlines()[-1]
        done[d["id"]] = {"number": int(url.rsplit("/", 1)[1]), "url": url}
        json.dump(done, open(out_path, "w"), indent=2)
        print(d["id"], url)
        time.sleep(1.5)
    return 0


if __name__ == "__main__":
    sys.exit(main())
