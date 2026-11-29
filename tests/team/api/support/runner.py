"""Executes one generated test case (from generated/test_data.json) against the live API.

For every case:
  1. golden-DB reset (pytest fixture), operation set-up calls (x-sqe-setup)
  2. resolve placeholders: {$fixture: name}, {$dynamic: stock_amount, offset}, {$date: today}, {$raw: text}
  3. READ BACK the shared record before: global stock_log + stock rows, and the target product
     (stock_amount, entries, bookings)
  4. send exactly the request of the case
  5. READ BACK again and check: status, error schema, response schema, and the effect
     (success => the documented change happened; rejection => NOTHING changed)
All problems are collected (soft assertions) so a failing case reports status AND state impact.
"""
import datetime as dt
import json

from .client import Api, RECORDER, snapshot
from .data import Contract

SEED_PRODUCT_IDS = {1, 2, 3, 4, 5, 6}
FIXTURE_PRODUCT = 1           # SQE Keyboard - every fixture booking is made on it
EPS = 1e-6
CASE_LOG = []                 # per-case evidence, written to test-results/case-log.json by conftest
SERVER_TODAY = {}             # filled once per session by conftest (server time zone!)
CONTRACT = None


def contract():
    global CONTRACT
    if CONTRACT is None:
        CONTRACT = Contract()
    return CONTRACT


class RawJson:
    def __init__(self, text):
        self.text = text


def body_to_text(body):
    """Serialise a body that may contain RawJson markers (e.g. the literal 1e400)."""
    raws = {}

    def walk(v):
        if isinstance(v, RawJson):
            key = f"__RAW_{len(raws)}__"
            raws[key] = v.text
            return key
        if isinstance(v, dict):
            return {k: walk(x) for k, x in v.items()}
        if isinstance(v, list):
            return [walk(x) for x in v]
        return v

    text = json.dumps(walk(body))
    for key, raw in raws.items():
        text = text.replace(f'"{key}"', raw)
    return text, bool(raws)


class Fixtures:
    """Creates the records named by {$fixture: ...} placeholders (on demand, cached per case)."""

    def __init__(self, api):
        self.api = api.as_role("manager")
        self.api.purpose = "fixture"
        self.cache = {}

    def get(self, name):
        if name not in self.cache:
            self.cache[name] = getattr(self, "fx_" + name)()
        return self.cache[name]

    def _purchase(self, amount=10):
        r = self.api.add(FIXTURE_PRODUCT, {"amount": amount, "location_id": 3, "best_before_date": "2030-01-01", "price": 1})
        assert r.status == 200, f"fixture purchase failed: {r}"
        return r.body

    def _consume(self, amount=1):
        r = self.api.consume(FIXTURE_PRODUCT, {"amount": amount})
        assert r.status == 200, f"fixture consume failed: {r}"
        return r.body

    def fx_active_purchase_booking(self):
        return self._purchase()[0]["id"]

    def fx_undone_booking(self):
        b = self._purchase()[0]["id"]
        assert self.api.undo_booking(b).status == 204
        return b

    def fx_active_consume_booking(self):
        self._purchase()
        return self._consume()[0]["id"]

    def fx_purchase_transaction(self):
        return self._purchase()[0]["transaction_id"]

    def fx_consume_transaction(self):
        self._purchase()
        return self._consume()[0]["transaction_id"]

    def fx_undone_transaction(self):
        t = self._purchase()[0]["transaction_id"]
        assert self.api.undo_transaction(t).status == 204
        return t

    def fx_stock_entry_id(self):
        e = self.api.readback().entries(FIXTURE_PRODUCT)
        assert e.status == 200 and e.body, "fixture stock_entry_id: product has no stock entries"
        return e.body[0]["stock_id"]


def global_state(api):
    rb = api.readback()
    log = rb.call("GET", "/objects/stock_log", content_type=None)
    stock = rb.call("GET", "/objects/stock", content_type=None)
    assert log.status == 200 and stock.status == 200
    norm = lambda rows: sorted((json.dumps(r, sort_keys=True) for r in rows))  # noqa: E731
    return {"stock_log": norm(log.body), "stock": norm(stock.body), "booking_count": len(log.body),
            "stock_rows": len(stock.body)}


def as_int(v):
    try:
        i = int(str(v))
    except (TypeError, ValueError):
        return None
    return i if str(i) == str(v) else None


def norm(v):
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, (int, float)):
        return round(float(v), 6)
    if isinstance(v, str):
        try:
            return round(float(v), 6) if v.strip() and v.replace(".", "", 1).replace("-", "", 1).isdigit() else v
        except ValueError:
            return v
    return v


class CaseRunner:
    def __init__(self, api, data):
        self.api = api
        self.data = data

    # ---------------------------------------------------------------- helpers
    def resolve(self, value, ctx):
        if isinstance(value, dict):
            if "$fixture" in value:
                return ctx["fixtures"].get(value["$fixture"])
            if "$dynamic" in value:
                return round(ctx["dynamic"](value["$dynamic"]) + value.get("offset", 0), 6)
            if "$date" in value:
                base = dt.date.fromisoformat(SERVER_TODAY["date"])
                return (base + dt.timedelta(days=value.get("offset_days", 0))).isoformat()
            if "$raw" in value:
                return RawJson(value["$raw"])
            return {k: self.resolve(v, ctx) for k, v in value.items()}
        if isinstance(value, list):
            return [self.resolve(v, ctx) for v in value]
        return value

    def target_product(self, op, path):
        tp = op.get("target_product") or {}
        if "fixed" in tp:
            return tp["fixed"]
        pid = as_int(path.get(tp.get("path")))
        return pid if pid in SEED_PRODUCT_IDS else tp.get("fallback", FIXTURE_PRODUCT)

    # ---------------------------------------------------------------- main
    def run(self, case):
        api = self.api
        op = self.data["operations"][case["operation"]]
        RECORDER.current_case = case["id"]
        for s in op.get("setup", []):
            sop = self.data["operations"][s["op"]]
            r = api.as_role("manager").call(sop["method"], sop["path"], s.get("path", {}), s.get("body"))
            assert r.status == sop["success_status"], f"setup call failed: {r}"

        fixtures = Fixtures(api)
        ctx = {"fixtures": fixtures}
        path = self.resolve(case["request"].get("path", {}), ctx)
        target = self.target_product(op, path)

        def dynamic(source):
            assert source == "stock_amount", source
            return float(api.readback().product(target).body["stock_amount"])

        ctx["dynamic"] = dynamic
        body = self.resolve(case["request"].get("body"), ctx) if op["has_body"] else None

        # the record actually touched by booking / transaction endpoints
        pre_booking = pre_tx = None
        if case["operation"] in ("undoBooking", "getBooking") and as_int(path.get("bookingId")) is not None:
            b = api.readback().booking(path["bookingId"])
            if b.status == 200:
                pre_booking = b.body
                target = int(b.body["product_id"])
        if case["operation"] in ("undoTransaction", "getTransaction"):
            t = api.readback().transaction(path.get("transactionId"))
            if t.status == 200:
                pre_tx = t.body
                target = int(t.body[0]["product_id"])

        before_g = global_state(api)
        before = snapshot(api, target)

        # ---- the request under test
        transport = case.get("transport", {})
        kw = {"path": path, "auth": case.get("auth", "valid"), "role": case.get("role", "manager"),
              "tags": [case["technique"]]}
        if op["has_body"]:
            kw["content_type"] = transport.get("content_type", "application/json") if "content_type" in transport \
                else "application/json"
            if "raw_body" in transport:
                kw["raw_body"] = transport["raw_body"]
            else:
                text, has_raw = body_to_text(body)
                kw["raw_body"] = text
        else:
            kw["content_type"] = None
        method = case.get("send_method", case["method"])
        r = api.call(method, op["path"], **kw)

        after_g = global_state(api)
        after = snapshot(api, target)

        problems = []
        exp = case["expected_status"]
        if r.status != exp:
            problems.append(f"status {r.status} != expected {exp}; body: {r.text[:300]}")
        expected_success = 200 <= exp < 300 and case.get("send_method") is None
        if not expected_success:
            if exp in (400, 403) and r.status == exp:
                if not (isinstance(r.body, dict) and isinstance(r.body.get("error_message"), str) and r.body["error_message"]):
                    problems.append(f"error body without error_message: {r.text[:200]}")
            if before_g["stock_log"] != after_g["stock_log"] or before_g["stock"] != after_g["stock"]:
                problems.append(
                    f"rejected request changed state: bookings {before_g['booking_count']}->{after_g['booking_count']}, "
                    f"stock rows {before_g['stock_rows']}->{after_g['stock_rows']}, "
                    f"product {target} stock_amount {before['stock_amount']}->{after['stock_amount']}")
        elif r.status == exp:
            problems += [f"response schema: {e}" for e in contract().validate(case["operation"], r.status, r.body)]
            problems += self.check_effect(case, op, path, body, r, before, after, before_g, after_g, pre_booking, pre_tx,
                                          target)
        CASE_LOG.append({"id": case["id"], "request": {"method": method, "path": path,
                                                      "body": body_to_text(body)[0] if body is not None else None,
                                                      "transport": transport, "auth": kw["auth"], "role": kw["role"]},
                         "status": r.status, "expected_status": exp, "response": r.text[:400],
                         "readback": {"product": target,
                                      "stock_amount": [before["stock_amount"], after["stock_amount"]],
                                      "product_bookings": [before["booking_count"], after["booking_count"]],
                                      "all_bookings": [before_g["booking_count"], after_g["booking_count"]],
                                      "all_stock_rows": [before_g["stock_rows"], after_g["stock_rows"]]},
                         "problems": problems})
        assert not problems, f"{case['id']}:\n  - " + "\n  - ".join(problems)

    # ---------------------------------------------------------------- effects
    def check_effect(self, case, op, path, body, r, before, after, before_g, after_g, pre_booking, pre_tx, target):
        p = []
        o = case["operation"]
        close = lambda a, b: a is not None and b is not None and abs(float(a) - float(b)) <= max(EPS, abs(float(b)) * 1e-9)  # noqa: E731
        unchanged = before_g["stock_log"] == after_g["stock_log"] and before_g["stock"] == after_g["stock"]
        if o in ("addProduct", "consumeProduct"):
            bookings = r.body
            if not bookings:
                return ["no bookings returned"]
            if len({b["transaction_id"] for b in bookings}) != 1:
                p.append("bookings of one request carry different transaction ids")
            posted = sum(float(b["amount"]) for b in bookings)
            sent = float(body["amount"]) if isinstance(body.get("amount"), (int, float)) else None
            if o == "addProduct":
                if posted <= 0:
                    p.append(f"purchase posted non-positive amount {posted}")
                if not close(after["stock_amount"], before["stock_amount"] + posted):
                    p.append(f"stock_amount {before['stock_amount']} + {posted} != {after['stock_amount']}")
                tare = int(before.get("tare", 0) or 0)
                if sent is not None and not tare and not close(posted, sent):
                    p.append(f"posted amount {posted} != sent amount {sent}")
            else:
                if posted >= 0:
                    p.append(f"consume posted non-negative amount {posted}")
                if not close(after["stock_amount"], before["stock_amount"] + posted):
                    p.append(f"stock_amount {before['stock_amount']} {posted} != {after['stock_amount']}")
                if sent is not None and not close(-posted, sent):
                    p.append(f"consumed amount {-posted} != sent amount {sent}")
            if after["booking_count"] != before["booking_count"] + len(bookings):
                p.append(f"booking count {before['booking_count']} + {len(bookings)} != {after['booking_count']}")
            if not close(after["entry_total"], after["stock_amount"]):
                p.append(f"entries total {after['entry_total']} != stock_amount {after['stock_amount']}")
            field = case.get("stored_as")
            if field and case.get("input") in body and body[case["input"]] is not None:
                sent_v, stored = norm(body[case["input"]]), norm(bookings[0].get(field))
                if sent_v != stored:
                    p.append(f"booking.{field} = {bookings[0].get(field)!r}, sent {body[case['input']]!r}")
        elif o == "getProductDetails":
            if not close(r.body["stock_amount"], after["entry_total"]):
                p.append(f"stock_amount {r.body['stock_amount']} != sum of entries {after['entry_total']}")
            if as_int(path["productId"]) is not None and int(r.body["product"]["id"]) != int(path["productId"]):
                p.append("returned another product")
            if not unchanged:
                p.append("GET changed state")
        elif o == "getProductStockEntries":
            pid = as_int(path["productId"])
            if any(int(e["product_id"]) != pid for e in r.body):
                p.append("entries of another product returned")
            if not unchanged:
                p.append("GET changed state")
        elif o == "getBooking":
            if int(r.body["id"]) != int(path["bookingId"]):
                p.append("returned another booking")
            if not unchanged:
                p.append("GET changed state")
        elif o == "getTransaction":
            if any(b["transaction_id"] != path["transactionId"] for b in r.body):
                p.append("bookings of another transaction returned")
            if not unchanged:
                p.append("GET changed state")
        elif o == "undoBooking":
            now = self.api.readback().booking(path["bookingId"])
            if now.status != 200 or int(now.body["undone"]) != 1:
                p.append(f"booking not undone after 204: {now}")
            if pre_booking is not None and not close(after["stock_amount"], before["stock_amount"] - float(pre_booking["amount"])):
                p.append(f"stock_amount {before['stock_amount']} - {pre_booking['amount']} != {after['stock_amount']}")
            if after_g["booking_count"] != before_g["booking_count"]:
                p.append("undo created/deleted bookings")
        elif o == "undoTransaction":
            now = self.api.readback().transaction(path["transactionId"])
            if now.status != 200 or any(int(b["undone"]) != 1 for b in now.body):
                p.append("not every booking of the transaction is undone")
            if pre_tx is not None:
                delta = sum(float(b["amount"]) for b in pre_tx if int(b["undone"]) == 0)
                if not close(after["stock_amount"], before["stock_amount"] - delta):
                    p.append(f"stock_amount {before['stock_amount']} - {delta} != {after['stock_amount']}")
        return p
