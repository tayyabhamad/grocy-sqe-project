"""Fixtures for the controlled failure-and-recovery tests (Area 3b).

Environment (all optional, defaults fit the local port plan in docs/sqe/01-setup.md):
  PERF_BASE_URL   Grocy base URL               (default http://127.0.0.1:18085)
  PERF_DB_PATH    SQLite file of that instance (default <repo>/instances/perf/grocy.db)
  PERF_INSTANCE   grocyctl instance name       (default perf) - reset before every test
  PERF_SKIP_RESET set to 1 if the instance is reset externally
  RECOVERY_EVIDENCE_DIR  where state snapshots are written
"""
import json
import os
import sqlite3
import subprocess
import sys
import urllib.error
import urllib.request

import pytest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
BASE_URL = os.environ.get("PERF_BASE_URL", "http://127.0.0.1:18085").rstrip("/")
INSTANCE = os.environ.get("PERF_INSTANCE", "perf")
DB_PATH = os.environ.get("PERF_DB_PATH", os.path.join(REPO_ROOT, "instances", INSTANCE, "grocy.db"))
EVIDENCE_DIR = os.environ.get(
    "RECOVERY_EVIDENCE_DIR", os.path.join(REPO_ROOT, "docs", "sqe", "evidence", "area3", "performance", "recovery"))
SEED = json.load(open(os.path.join(REPO_ROOT, "tests", "team", "scripts", "seed_data.json"), encoding="utf-8"))
MANAGER_KEY = SEED["users"]["manager"]["api_key"]


class Api:
    """Minimal JSON client for the Grocy REST API (manager API key)."""

    def __init__(self, base, key):
        self.base, self.key = base, key

    def call(self, method, path, body=None, timeout=120):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + "/api" + path, data=data, method=method)
        req.add_header("Content-Type", "application/json")
        req.add_header("GROCY-API-KEY", self.key)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                return r.status, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as e:
            raw = e.read()
            try:
                return e.code, json.loads(raw)
            except ValueError:
                return e.code, raw.decode(errors="replace")


class StorageFault:
    """Test double for the storage dependency: a *fault-injecting stub* inside SQLite itself.

    While active, temporary BEFORE triggers make every write to the ``stock`` table fail with
    ``RAISE(ABORT, 'SQE fault injection: storage unavailable')`` - the same error path a full disk,
    a read-only file or an I/O error would take through PDO. Writes to other tables (``stock_log``)
    still succeed, so the fault strikes *in the middle* of a booking, after Grocy has written the
    journal row but before the stock row is stored. ``restore()`` drops the triggers again.
    """

    TRIGGERS = {
        "stock_insert": ["CREATE TRIGGER sqe_fault_stock_ins BEFORE INSERT ON stock "
                         "BEGIN SELECT RAISE(ABORT, 'SQE fault injection: storage unavailable'); END;"],
        "stock_update_delete": ["CREATE TRIGGER sqe_fault_stock_upd BEFORE UPDATE ON stock "
                                "BEGIN SELECT RAISE(ABORT, 'SQE fault injection: storage unavailable'); END;",
                                "CREATE TRIGGER sqe_fault_stock_del BEFORE DELETE ON stock "
                                "BEGIN SELECT RAISE(ABORT, 'SQE fault injection: storage unavailable'); END;"],
    }
    NAMES = ["sqe_fault_stock_ins", "sqe_fault_stock_upd", "sqe_fault_stock_del"]

    def __init__(self, db_path, mode):
        self.db_path, self.mode = db_path, mode

    def inject(self):
        con = sqlite3.connect(self.db_path, timeout=30)
        for sql in self.TRIGGERS[self.mode]:
            con.execute(sql)
        con.commit()
        con.close()

    def restore(self):
        remove_fault_triggers(self.db_path)

    def __enter__(self):
        self.inject()
        return self

    def __exit__(self, *exc):
        self.restore()
        return False


def remove_fault_triggers(db_path):
    con = sqlite3.connect(db_path, timeout=30)
    for n in StorageFault.NAMES:
        con.execute(f"DROP TRIGGER IF EXISTS {n}")
    con.commit()
    con.close()


def db_state(db_path, product_id, api):
    """Persisted state of one product: API view (stock_amount) + raw stock / stock_log rows."""
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=30)
    stock = [dict(zip(("id", "amount", "stock_id"), r)) for r in
             con.execute("SELECT id, amount, stock_id FROM stock WHERE product_id = ? ORDER BY id", (product_id,))]
    log = [dict(zip(("id", "amount", "transaction_type", "stock_id", "undone", "transaction_id"), r)) for r in
           con.execute("SELECT id, amount, transaction_type, stock_id, undone, transaction_id FROM stock_log "
                       "WHERE product_id = ? ORDER BY id", (product_id,))]
    con.close()
    status, details = api.call("GET", f"/stock/products/{product_id}")
    stock_ids = {s["stock_id"] for s in stock}
    active = [l for l in log if l["undone"] == 0]
    return {
        "api_status": status,
        "api_stock_amount": float(details["stock_amount"]) if status == 200 else None,
        "stock_rows": stock,
        "stock_sum": float(sum(s["amount"] for s in stock)),
        "stock_log_rows": log,
        "active_purchase_bookings": [l for l in active if l["transaction_type"] == "purchase"],
        "active_consume_bookings": [l for l in active if l["transaction_type"] == "consume"],
        "journal_net_amount": float(sum(l["amount"] for l in active)),
        "orphan_purchase_bookings": [l for l in active if l["transaction_type"] == "purchase" and l["stock_id"] not in stock_ids],
    }


def save_evidence(name, payload):
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    with open(os.path.join(EVIDENCE_DIR, f"{name}.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, default=str)


@pytest.fixture(scope="session")
def api():
    a = Api(BASE_URL, MANAGER_KEY)
    try:
        status, _ = a.call("GET", "/system/info", timeout=10)
    except Exception as ex:  # pragma: no cover - environment problem, not a test result
        pytest.exit(f"Grocy not reachable at {BASE_URL}: {ex}", returncode=2)
    if status != 200:
        pytest.exit(f"Grocy at {BASE_URL} answered {status} for /api/system/info", returncode=2)
    return a


@pytest.fixture()
def fresh_instance(api):
    """Golden seeded data before each test; fault triggers removed afterwards even if a test fails."""
    if os.environ.get("PERF_SKIP_RESET") != "1":
        subprocess.run([sys.executable, "-I", os.path.join(REPO_ROOT, "tests", "team", "scripts", "grocyctl.py"),
                        "reset", INSTANCE], check=True, cwd=REPO_ROOT)
    remove_fault_triggers(DB_PATH)
    yield DB_PATH
    remove_fault_triggers(DB_PATH)
