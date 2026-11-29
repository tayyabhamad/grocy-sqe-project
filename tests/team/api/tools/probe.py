"""Exploratory probe used to verify every statement of openapi/stock-workflows.openapi.yaml
against the running instance BEFORE the tests were written.

    python tests/team/api/tools/probe.py [out.json]

Each probe resets the instance to the golden DB, runs optional setup calls, sends one
request and stores status + headers + (truncated) body. The raw output is kept as evidence
in docs/sqe/evidence/area2/probe/.
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from support.client import Api, reset_instance, snapshot, REPO_ROOT  # noqa: E402

OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else REPO_ROOT / "docs/sqe/evidence/area2/probe/probe-results.json"

api = Api(purpose="probe")
P_ADD = "/stock/products/{productId}/add"
P_CON = "/stock/products/{productId}/consume"

results = []


def probe(name, method, template, path=None, body=None, raw=None, ctype="application/json", auth="valid",
          role="manager", setup=None, readback=None):
    reset_instance()
    ctx = {}
    if setup:
        ctx = setup() or {}
    path = {k: (v(ctx) if callable(v) else v) for k, v in (path or {}).items()}
    kw = dict(path=path, content_type=ctype, auth=auth, role=role)
    if raw is not None:
        kw["raw_body"] = raw
    elif body is not None:
        kw["json_body"] = body
    r = api.call(method, template, **kw)
    rec = {"probe": name, "request": {"method": method, "template": template, "path": path, "body": body,
                                      "raw": raw, "content_type": ctype, "auth": auth, "role": role},
           "status": r.status, "content_type": r.headers.get("Content-Type"), "body": r.text[:1500]}
    if readback:
        s = snapshot(api, readback)
        rec["readback"] = {"stock_amount": s["stock_amount"], "booking_count": s["booking_count"],
                           "entries": [(e["amount"], e["best_before_date"], e["location_id"]) for e in s["entries"]]}
    results.append(rec)
    print(f"{r.status:>3} {name:55s} {r.text[:140]!r}")
    return r


def purchase(pid=1, amount=10, **extra):
    r = api.add(pid, {"amount": amount, **extra})
    assert r.status == 200, r
    return {"booking": r.body[0]["id"], "tx": r.body[0]["transaction_id"], "stock_id": r.body[0]["stock_id"]}


# --- authentication / authorisation
probe("auth none GET product", "GET", "/stock/products/{productId}", {"productId": 1}, ctype=None, auth="none")
probe("auth invalid GET product", "GET", "/stock/products/{productId}", {"productId": 1}, ctype=None, auth="invalid")
probe("auth none POST add", "POST", P_ADD, {"productId": 1}, {"amount": 1}, auth="none", readback=1)
probe("clerk add", "POST", P_ADD, {"productId": 1}, {"amount": 1}, role="clerk", readback=1)
probe("clerk consume", "POST", P_CON, {"productId": 2}, {"amount": 1}, role="clerk", readback=2)
probe("clerk undo booking", "POST", "/stock/bookings/{bookingId}/undo", {"bookingId": lambda c: c["booking"]},
      ctype=None, role="clerk", setup=purchase, readback=1)
probe("clerk undo transaction", "POST", "/stock/transactions/{transactionId}/undo", {"transactionId": lambda c: c["tx"]},
      ctype=None, role="clerk", setup=purchase, readback=1)
probe("clerk GET product", "GET", "/stock/products/{productId}", {"productId": 2}, ctype=None, role="clerk")
probe("clerk GET booking", "GET", "/stock/bookings/{bookingId}", {"bookingId": 1}, ctype=None, role="clerk")

# --- add: amount
for v in [10, 0.01, 0, -1, "5", "abc", "5abc", None, True, False, [1], 1e300]:
    probe(f"add amount={v!r}", "POST", P_ADD, {"productId": 1}, {"amount": v}, readback=1)
probe("add amount=1e400 (raw)", "POST", P_ADD, {"productId": 1}, raw='{"amount": 1e400}', readback=1)
probe("add amount missing", "POST", P_ADD, {"productId": 1}, {"price": 1}, readback=1)
probe("add empty object", "POST", P_ADD, {"productId": 1}, {}, readback=1)
probe("add malformed json", "POST", P_ADD, {"productId": 1}, raw='{"amount": 1', readback=1)
probe("add json array body", "POST", P_ADD, {"productId": 1}, raw='[1]', readback=1)
probe("add text/plain", "POST", P_ADD, {"productId": 1}, {"amount": 1}, ctype="text/plain", readback=1)
probe("add no content-type", "POST", P_ADD, {"productId": 1}, {"amount": 1}, ctype=None, readback=1)
probe("add json+charset", "POST", P_ADD, {"productId": 1}, {"amount": 1}, ctype="application/json; charset=utf-8", readback=1)
# --- add: productId
for v in [0, -1, 999999, 6, "abc", "1.5", "1e1"]:
    probe(f"add productId={v!r}", "POST", P_ADD, {"productId": v}, {"amount": 1})
# --- add: dates
for v in ["2999-12-31", "3000-01-01", "2026-02-30", "2028-02-29", "2026-13-01", "31/12/2026", "", "not-a-date", "1900-01-01", 20261231]:
    probe(f"add best_before_date={v!r}", "POST", P_ADD, {"productId": 1}, {"amount": 1, "best_before_date": v}, readback=1)
for v in ["2026-01-01", "2026-02-30", "2999-12-31", "x"]:
    probe(f"add purchased_date={v!r}", "POST", P_ADD, {"productId": 1}, {"amount": 1, "purchased_date": v}, readback=1)
# --- add: price
for v in [0, 1.5, -0.01, -1, "abc", 1e12, None]:
    probe(f"add price={v!r}", "POST", P_ADD, {"productId": 1}, {"amount": 1, "price": v}, readback=1)
# --- add: location
for v in [3, 5, 999, 0, -1, "abc"]:
    probe(f"add location_id={v!r}", "POST", P_ADD, {"productId": 1}, {"amount": 1, "location_id": v}, readback=1)
    probe(f"add location_id={v!r} + date", "POST", P_ADD, {"productId": 1},
          {"amount": 1, "location_id": v, "best_before_date": "2030-01-01"}, readback=1)
probe("add shopping_location_id=999", "POST", P_ADD, {"productId": 1}, {"amount": 1, "shopping_location_id": 999}, readback=1)
# --- add: transaction_type / label
for v in ["purchase", "inventory-correction", "self-production", "consume", "bogus", ""]:
    probe(f"add transaction_type={v!r}", "POST", P_ADD, {"productId": 1}, {"amount": 1, "transaction_type": v}, readback=1)
for v in [0, 1, 2, 3, -1]:
    probe(f"add stock_label_type={v!r} amount=2.5", "POST", P_ADD, {"productId": 1}, {"amount": 2.5, "stock_label_type": v}, readback=1)
probe("add note html", "POST", P_ADD, {"productId": 1}, {"amount": 1, "note": "<script>alert(1)</script>ok"}, readback=1)
# --- add: BR-02 defaults
for pid, loc in [(3, None), (3, 5), (4, None), (4, 2), (4, 5), (1, None), (1, 5)]:
    body = {"amount": 1}
    if loc:
        body["location_id"] = loc
    probe(f"BR-02 add product {pid} location {loc}", "POST", P_ADD, {"productId": pid}, body, readback=pid)
# --- add: BR-03 tare (flour stock 1000 net, tare 200)
for v in [1199, 1200, 1201, 1300, 200, 100]:
    probe(f"BR-03 add flour gross={v}", "POST", P_ADD, {"productId": 5}, {"amount": v}, readback=5)

# --- consume (mouse stock 5)
for v in [1, 5, 4.99, 5.01, 6, 0, -1, "abc", None, True]:
    probe(f"consume amount={v!r}", "POST", P_CON, {"productId": 2}, {"amount": v}, readback=2)
probe("consume missing amount", "POST", P_CON, {"productId": 2}, {"spoiled": True}, readback=2)
probe("consume keyboard (stock 0)", "POST", P_CON, {"productId": 1}, {"amount": 1}, readback=1)
for v in [0, -1, 999999, 6, "abc"]:
    probe(f"consume productId={v!r}", "POST", P_CON, {"productId": v}, {"amount": 1})
for v in [True, False, 1, 0, "yes", [1]]:
    probe(f"consume spoiled={v!r}", "POST", P_CON, {"productId": 2}, {"amount": 1, "spoiled": v}, readback=2)
for v in [3, 2, 999, 0, "abc"]:
    probe(f"consume location_id={v!r}", "POST", P_CON, {"productId": 2}, {"amount": 1, "location_id": v}, readback=2)
probe("consume stock_entry_id=nonexistent", "POST", P_CON, {"productId": 2}, {"amount": 1, "stock_entry_id": "nope"}, readback=2)
probe("consume transaction_type=inventory-correction", "POST", P_CON, {"productId": 2},
      {"amount": 1, "transaction_type": "inventory-correction"}, readback=2)
probe("consume transaction_type=bogus", "POST", P_CON, {"productId": 2}, {"amount": 1, "transaction_type": "bogus"}, readback=2)
probe("consume text/plain", "POST", P_CON, {"productId": 2}, {"amount": 1}, ctype="text/plain", readback=2)
probe("consume malformed json", "POST", P_CON, {"productId": 2}, raw='{"amount":', readback=2)
for v in [1300, 1201, 1200, 1100, 200, 199, 0]:
    probe(f"BR-03 consume flour gross={v}", "POST", P_CON, {"productId": 5}, {"amount": v}, readback=5)

# --- GET product / entries
for v in [1, 2, 0, 999999, 6, "abc", -1]:
    probe(f"GET product {v!r}", "GET", "/stock/products/{productId}", {"productId": v}, ctype=None)
    probe(f"GET entries {v!r}", "GET", "/stock/products/{productId}/entries", {"productId": v}, ctype=None)

# --- bookings / transactions
for v in [1, 0, 999999, "abc", -1]:
    probe(f"GET booking {v!r}", "GET", "/stock/bookings/{bookingId}", {"bookingId": v}, ctype=None)
    probe(f"undo booking {v!r}", "POST", "/stock/bookings/{bookingId}/undo", {"bookingId": v}, ctype=None)
for v in ["nope", "0", "abc'--"]:
    probe(f"GET transaction {v!r}", "GET", "/stock/transactions/{transactionId}", {"transactionId": v}, ctype=None)
    probe(f"undo transaction {v!r}", "POST", "/stock/transactions/{transactionId}/undo", {"transactionId": v}, ctype=None)


def purchased_then_undone():
    c = purchase()
    assert api.undo_booking(c["booking"]).status == 204
    return c


def purchased_then_partly_consumed():
    c = purchase()
    r = api.consume(1, {"amount": 4})
    c["consume_booking"] = r.body[0]["id"]
    c["consume_tx"] = r.body[0]["transaction_id"]
    return c


probe("undo purchase booking", "POST", "/stock/bookings/{bookingId}/undo", {"bookingId": lambda c: c["booking"]},
      ctype=None, setup=purchase, readback=1)
probe("undo purchase booking twice", "POST", "/stock/bookings/{bookingId}/undo", {"bookingId": lambda c: c["booking"]},
      ctype=None, setup=purchased_then_undone, readback=1)
probe("GET undone booking", "GET", "/stock/bookings/{bookingId}", {"bookingId": lambda c: c["booking"]},
      ctype=None, setup=purchased_then_undone)
probe("undo purchase after partial consume (A-02)", "POST", "/stock/bookings/{bookingId}/undo",
      {"bookingId": lambda c: c["booking"]}, ctype=None, setup=purchased_then_partly_consumed, readback=1)
probe("undo consume booking", "POST", "/stock/bookings/{bookingId}/undo", {"bookingId": lambda c: c["consume_booking"]},
      ctype=None, setup=purchased_then_partly_consumed, readback=1)
probe("undo purchase transaction", "POST", "/stock/transactions/{transactionId}/undo", {"transactionId": lambda c: c["tx"]},
      ctype=None, setup=purchase, readback=1)
probe("GET transaction", "GET", "/stock/transactions/{transactionId}", {"transactionId": lambda c: c["tx"]},
      ctype=None, setup=purchase)
probe("undo with body text/plain", "POST", "/stock/bookings/{bookingId}/undo", {"bookingId": lambda c: c["booking"]},
      body={"x": 1}, ctype="text/plain", setup=purchase, readback=1)

# --- wrong method
for m, t in [("GET", P_ADD), ("PUT", P_CON), ("DELETE", "/stock/products/{productId}"), ("POST", "/stock/products/{productId}/entries"),
             ("DELETE", "/stock/bookings/{bookingId}"), ("GET", "/stock/bookings/{bookingId}/undo"),
             ("PUT", "/stock/transactions/{transactionId}"), ("GET", "/stock/transactions/{transactionId}/undo")]:
    probe(f"{m} {t}", m, t, {"productId": 1, "bookingId": 1, "transactionId": "x"}, ctype=None)

# --- duplicates (A-01)
reset_instance()
first = api.add(1, {"amount": 10, "price": 2})
second = api.add(1, {"amount": 10, "price": 2})
s = snapshot(api, 1)
results.append({"probe": "duplicate purchase twice", "status": [first.status, second.status],
                "readback": {"stock_amount": s["stock_amount"], "booking_count": s["booking_count"],
                             "entries": len(s["entries"])}})
print("duplicate purchase:", first.status, second.status, s["stock_amount"], s["booking_count"])

reset_instance()
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(results, indent=1), encoding="utf-8")
print(f"{len(results)} probes -> {OUT}")
