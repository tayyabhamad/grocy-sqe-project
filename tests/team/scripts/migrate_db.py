"""Run Grocy's schema migrations for one data instance.

Grocy migrates its SQLite database on the first request to "/".  The PHP 8.5.13
Windows build bundles SQLite 3.54.1, which rejects migration 0210 ("VIEWs and/or
subqueries nested too deep", see docs/defects/ENV-01).  This helper calls "/"
repeatedly; whenever an .sql migration fails inside PHP it applies that one file
with Python's sqlite3 (3.49.x), records it in the migrations table and retries.
On Linux/CI (system SQLite 3.45) the first call succeeds and nothing else runs.

Usage: python -I migrate_db.py <instance_dir> <base_url>
"""
import os
import sqlite3
import sys
import time
import urllib.request
import urllib.error

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
MIGRATIONS = os.path.join(ROOT, "migrations")


def call_root(base_url):
    try:
        with urllib.request.urlopen(base_url.rstrip("/") + "/?nodemodata", timeout=120) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def applied(db):
    con = sqlite3.connect(db)
    try:
        return {row[0] for row in con.execute("SELECT migration FROM migrations")}
    except sqlite3.OperationalError:
        return set()
    finally:
        con.close()


def main():
    instance, base_url = sys.argv[1], sys.argv[2]
    db = os.path.join(instance, "grocy.db")
    files = sorted(f for f in os.listdir(MIGRATIONS) if f.endswith((".sql", ".php")))
    for attempt in range(50):
        status = call_root(base_url)
        if status in (200, 302):
            print(f"migrations complete after {attempt} python-applied file(s)")
            return 0
        done = applied(db)
        pending = [f for f in files if int(f.split(".")[0]) not in done and not f.startswith("8888")]
        if not pending:
            print("no pending migration but root still fails, status", status)
            return 1
        nxt = pending[0]
        if not nxt.endswith(".sql"):
            print("PHP migration failed, cannot apply from Python:", nxt)
            return 1
        con = sqlite3.connect(db)
        con.executescript(open(os.path.join(MIGRATIONS, nxt), encoding="utf-8").read())
        con.execute("INSERT INTO migrations (migration) VALUES (?)", (int(nxt.split(".")[0]),))
        con.commit()
        con.close()
        print("applied with python sqlite", sqlite3.sqlite_version, ":", nxt)
        time.sleep(0.2)
    return 1


if __name__ == "__main__":
    sys.exit(main())
