"""HTTP client for the Grocy stock API used by the Area 2 tests.

Configuration (environment variables, all optional):

    GROCY_API_BASE_URL   base URL of the instance            default http://127.0.0.1:18081
    GROCY_API_INSTANCE   grocyctl instance name to reset      default api
    GROCY_API_RESET      "grocyctl" (restore golden DB) or "none"   default grocyctl

Every request goes through ``Api.call`` which records (method, route template, status,
auth variant, role, test case id) so that ``tools/api_coverage.py`` can measure API
coverage from real traffic instead of from a hand-written list.
"""
import importlib.util
import json
import os
import pathlib
import threading

import requests

API_DIR = pathlib.Path(__file__).resolve().parents[1]          # tests/team/api
REPO_ROOT = API_DIR.parents[2]                                  # repository root
SCRIPTS_DIR = REPO_ROOT / "tests" / "team" / "scripts"
BASE_URL = os.environ.get("GROCY_API_BASE_URL", "http://127.0.0.1:18081").rstrip("/")
INSTANCE = os.environ.get("GROCY_API_INSTANCE", "api")
RESET_MODE = os.environ.get("GROCY_API_RESET", "grocyctl")

with open(SCRIPTS_DIR / "seed_data.json", encoding="utf-8") as _f:
    SEED = json.load(_f)
KEYS = {name: SEED["users"][name]["api_key"] for name in ("admin", "manager", "clerk")}

_MISSING = object()

# ---------------------------------------------------------------- instance reset
_grocyctl = None


def _load_grocyctl():
    global _grocyctl
    if _grocyctl is None:
        spec = importlib.util.spec_from_file_location("grocyctl", SCRIPTS_DIR / "grocyctl.py")
        _grocyctl = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_grocyctl)
    return _grocyctl


def reset_instance():
    """Restore the seeded golden database of the instance (no-op if GROCY_API_RESET=none)."""
    if RESET_MODE == "none":
        return
    _load_grocyctl().reset(INSTANCE)


def seed_info():
    path = REPO_ROOT / "instances" / INSTANCE / "seed_info.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


# ---------------------------------------------------------------- call recorder
class Recorder:
    """Collects every API call made while a test runs (thread-safe, process-local)."""

    def __init__(self):
        self.lock = threading.Lock()
        self.calls = []
        self.current_test = None
        self.current_case = None

    def add(self, entry):
        with self.lock:
            entry["test"] = self.current_test
            entry["case_id"] = self.current_case
            self.calls.append(entry)


RECORDER = Recorder()


class Response:
    """Small wrapper: status, parsed JSON body (or raw text), headers."""

    def __init__(self, r):
        self.raw = r
        self.status = r.status_code
        self.headers = r.headers
        self.text = r.text
        try:
            self.body = r.json() if r.text else None
        except ValueError:
            self.body = r.text

    @property
    def error_message(self):
        return self.body.get("error_message") if isinstance(self.body, dict) else None

    def __repr__(self):
        return f"<Response {self.status} {self.text[:300]!r}>"


class Api:
    def __init__(self, base_url=BASE_URL, role="manager", purpose="test"):
        self.base = base_url + "/api"
        self.role = role
        self.purpose = purpose
        self.session = requests.Session()

    def as_role(self, role):
        return Api(self.base[:-4], role=role, purpose=self.purpose)

    def readback(self):
        """Client for read-back calls (recorded with purpose=readback, manager role)."""
        return Api(self.base[:-4], role="manager", purpose="readback")

    def call(self, method, template, path=None, json_body=_MISSING, raw_body=None,
             content_type="application/json", auth="valid", role=None, params=None,
             tags=None):
        """Send one request.

        template      route template, e.g. "/stock/products/{productId}/add"
        path          dict of path parameter values (inserted verbatim, str())
        json_body     JSON-serialisable body (omit for no body)
        raw_body      raw bytes/str body (used for malformed JSON tests)
        content_type  Content-Type header (None = do not send the header)
        auth          "valid" | "none" | "invalid"
        role          admin | manager | clerk (default: this client's role)
        tags          extra labels recorded for coverage (e.g. ["malformed-json"])
        """
        role = role or self.role
        url = self.base + template.format(**{k: str(v) for k, v in (path or {}).items()})
        headers = {}
        if content_type is not None:
            headers["Content-Type"] = content_type
        if auth == "valid":
            headers["GROCY-API-KEY"] = KEYS[role]
        elif auth == "invalid":
            headers["GROCY-API-KEY"] = "sqe-invalid-key-does-not-exist-0000000000000000"
        data = None
        if raw_body is not None:
            data = raw_body.encode() if isinstance(raw_body, str) else raw_body
        elif json_body is not _MISSING:
            data = json.dumps(json_body).encode()
        r = self.session.request(method, url, data=data, headers=headers, params=params, timeout=60)
        resp = Response(r)
        RECORDER.add({
            "method": method.upper(), "template": template, "status": resp.status,
            "auth": auth, "role": role if auth == "valid" else None, "purpose": self.purpose,
            "content_type": content_type, "has_body": data is not None, "tags": list(tags or []),
        })
        return resp

    # ---- convenience wrappers for the eight endpoints under test
    def add(self, product_id, body, **kw):
        return self.call("POST", "/stock/products/{productId}/add", {"productId": product_id}, body, **kw)

    def consume(self, product_id, body, **kw):
        return self.call("POST", "/stock/products/{productId}/consume", {"productId": product_id}, body, **kw)

    def product(self, product_id, **kw):
        return self.call("GET", "/stock/products/{productId}", {"productId": product_id}, content_type=None, **kw)

    def entries(self, product_id, **kw):
        return self.call("GET", "/stock/products/{productId}/entries", {"productId": product_id}, content_type=None, **kw)

    def booking(self, booking_id, **kw):
        return self.call("GET", "/stock/bookings/{bookingId}", {"bookingId": booking_id}, content_type=None, **kw)

    def undo_booking(self, booking_id, **kw):
        return self.call("POST", "/stock/bookings/{bookingId}/undo", {"bookingId": booking_id}, content_type=None, **kw)

    def transaction(self, transaction_id, **kw):
        return self.call("GET", "/stock/transactions/{transactionId}", {"transactionId": transaction_id}, content_type=None, **kw)

    def undo_transaction(self, transaction_id, **kw):
        return self.call("POST", "/stock/transactions/{transactionId}/undo", {"transactionId": transaction_id}, content_type=None, **kw)

    # ---- read-back of the shared record (helper endpoint, not under test)
    def stock_log(self, product_id):
        r = self.call("GET", "/objects/stock_log", content_type=None, role="manager",
                      params={"query[]": f"product_id={product_id}"})
        assert r.status == 200, r
        return r.body


def snapshot(api, product_id):
    """Read back the shared record of a product: stock amount, entries and bookings."""
    rb = api.readback()
    p = rb.product(product_id)
    e = rb.entries(product_id)
    log = rb.stock_log(product_id)
    return {
        "product_status": p.status,
        "tare": int(p.body["product"]["enable_tare_weight_handling"]) if p.status == 200 else None,
        "stock_amount": float(p.body["stock_amount"]) if p.status == 200 else None,
        "entries": e.body if e.status == 200 else None,
        "entry_total": round(sum(float(x["amount"]) for x in e.body), 6) if e.status == 200 else None,
        "bookings": log,
        "booking_count": len(log),
        "active_bookings": [b for b in log if int(b["undone"]) == 0],
    }
