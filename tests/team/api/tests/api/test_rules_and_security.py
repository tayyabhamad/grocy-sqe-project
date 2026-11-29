"""Business-rule rejections with exact messages (FR-03 / FR-06 / BR-01) and error hygiene (A-03)."""
import re

import pytest

from support.client import Api, BASE_URL, KEYS, snapshot
from support.marks import case, defect

KB, MOUSE, MILK, FLOUR, INACTIVE = 1, 2, 3, 5, 6
LEAK = re.compile(r"stack_trace|error_details|SQLSTATE|[A-Za-z]:\\\\|/home/|/var/www|/usr/|\.php", re.I)


def unchanged(api, pid, fn):
    before = snapshot(api, pid)
    r = fn()
    after = snapshot(api, pid)
    assert after["stock_amount"] == before["stock_amount"] and after["bookings"] == before["bookings"] \
        and after["entries"] == before["entries"], f"state changed: {before['stock_amount']} -> {after['stock_amount']}"
    return r


# ----------------------------------------------------------------------------- rule rejections
RULES = [
    ("API-RR-01", KB, "add", {"amount": 0}, "Amount can't be <= 0", ["FR-03", "BR-01"]),
    ("API-RR-02", INACTIVE, "add", {"amount": 1}, "Product does not exist or is inactive", ["FR-03"]),
    ("API-RR-03", MOUSE, "consume", {"amount": 5.01},
     "Amount to be consumed cannot be > current unopened stock amount (if supplied, at the desired location)", ["FR-06", "BR-01"]),
    ("API-RR-04", MOUSE, "consume", {"amount": 1, "location_id": 2},
     "Amount to be consumed cannot be > current unopened stock amount (if supplied, at the desired location)", ["FR-06", "FR-08"]),
    ("API-RR-05", MILK, "consume", {"amount": 1},
     "Amount to be consumed cannot be > current unopened stock amount (if supplied, at the desired location)", ["FR-06"]),
    ("API-RR-06", KB, "add", {"amount": 1, "location_id": 999}, "Location does not exist", ["FR-03"]),
    ("API-RR-11", KB, "add", {"amount": 1, "transaction_type": "consume"},
     "Transaction type consume is not valid (StockService.AddProduct)", ["FR-01"]),
    ("API-RR-12", MOUSE, "consume", {"amount": -1}, "Amount can't be <= 0", ["FR-06", "BR-01"]),
]


@pytest.mark.rule
@pytest.mark.parametrize("cid,pid,op,body,message,reqs",
                         [pytest.param(*r, id=r[0], marks=case(r[0], *r[5])) for r in RULES])
def test_rule_rejection_message_and_no_change(api, cid, pid, op, body, message, reqs):
    r = unchanged(api, pid, lambda: (api.add if op == "add" else api.consume)(pid, body))
    assert r.status == 400 and r.error_message == message


@pytest.mark.rule
@defect("D-A2-05")
@case("API-RR-07", "FR-03", "FR-01")
def test_purchase_at_non_existing_location_with_due_date(api):
    r = unchanged(api, KB, lambda: api.add(KB, {"amount": 1, "location_id": 999, "best_before_date": "2030-01-01"}))
    assert r.status == 400 and r.error_message == "Location does not exist"


@pytest.mark.rule
@defect("D-A2-14")
@case("API-RR-08", "FR-08")
def test_unknown_stock_entry_gives_meaningful_error(api):
    r = unchanged(api, MOUSE, lambda: api.consume(MOUSE, {"amount": 1, "stock_entry_id": "sqe-no-such-entry"}))
    assert r.status == 400
    assert "transaction" not in r.error_message.lower(), r.error_message


@pytest.mark.rule
@defect("D-A2-12")
@case("API-RR-09", "FR-01")
def test_label_per_unit_with_fractional_amount(api):
    r = api.add(KB, {"amount": 2.5, "stock_label_type": 2})
    s = snapshot(api, KB)
    assert r.status == 400 or s["stock_amount"] == 2.5, f"{r.status}: stock_amount {s['stock_amount']} for amount 2.5"


@pytest.mark.rule
@defect("D-A2-16")
@case("API-RR-13", "FR-08", "FR-06", "BR-01")
def test_consume_more_than_selected_entry_holds(api):
    """CR-01: with stock_entry_id the amount is checked against the PRODUCT total, not the entry.
    Expected: reject (400) and nothing changes - or consume exactly the requested amount."""
    api.add(KB, {"amount": 5, "best_before_date": "2029-01-01"})
    later = api.add(KB, {"amount": 5, "best_before_date": "2031-01-01"}).body[0]["stock_id"]
    before = snapshot(api, KB)
    r = api.consume(KB, {"amount": 7, "stock_entry_id": later})
    after = snapshot(api, KB)
    consumed = before["stock_amount"] - after["stock_amount"]
    assert (r.status == 400 and consumed == 0) or (r.status == 200 and consumed == 7), \
        f"status {r.status}; requested 7 from an entry holding 5, consumed {consumed}; body {r.text[:200]}"


@pytest.mark.rule
@defect("D-A2-14")
@case("API-RR-10", "BR-03")
def test_tare_zero_consume_gives_meaningful_error(api):
    r = unchanged(api, FLOUR, lambda: api.consume(FLOUR, {"amount": 1200}))
    assert r.status == 400
    assert "transaction" not in r.error_message.lower(), r.error_message


# ----------------------------------------------------------------------------- error hygiene / auth details
@pytest.mark.security
@case("API-SEC-01", "FR-03")
def test_handled_400_reveals_no_internals(api):
    r = api.add(KB, {"amount": 0})
    assert r.status == 400 and not LEAK.search(r.text)


@pytest.mark.security
@defect("D-A2-02")
@case("API-SEC-02", "FR-03")
def test_bad_content_type_reveals_no_internals(api):
    r = api.add(KB, {"amount": 1}, content_type="text/plain")
    assert r.status == 400
    assert not LEAK.search(r.text), r.text[:300]


@pytest.mark.security
@defect("D-A2-02")
@case("API-SEC-03", "FR-10")
def test_forbidden_reveals_no_internals(api):
    r = api.as_role("clerk").consume(MOUSE, {"amount": 1})
    assert r.status == 403
    assert not LEAK.search(r.text), r.text[:300]


@pytest.mark.security
@defect("D-A2-02")
@case("API-SEC-04", "FR-03")
def test_server_error_reveals_no_internals(api):
    r = api.add(KB, {"amount": "abc"})
    assert not LEAK.search(r.text), f"{r.status}: {r.text[:300]}"


@pytest.mark.security
@defect("D-A2-02")
@case("API-SEC-10", "FR-03")
def test_database_error_reveals_no_internals(api):
    r = unchanged(api, KB, lambda: api.add(KB, {"amount": 1, "note": [1]}))
    assert r.status == 400
    assert not LEAK.search(r.text), r.text[:300]


@pytest.mark.security
@case("API-SEC-05", "FR-10")
def test_api_key_in_query_string_is_accepted(api):
    """Documented upstream; recorded as weakness W-04 (keys end up in URLs and server logs)."""
    r = Api().session.get(BASE_URL + "/api/stock/products/2", params={"GROCY-API-KEY": KEYS["manager"]}, timeout=30)
    assert r.status_code == 200


@pytest.mark.security
@defect("D-A2-15")
@case("API-SEC-06", "FR-10")
def test_401_has_json_error_body(api):
    r = api.product(KB, auth="none")
    assert r.status == 401
    assert r.headers.get("Content-Type", "").startswith("application/json") and r.error_message, \
        f"Content-Type={r.headers.get('Content-Type')!r} body={r.text!r}"


@pytest.mark.security
@case("API-SEC-07", "FR-10")
def test_invalid_key_cannot_write(api):
    r = unchanged(api, MOUSE, lambda: api.consume(MOUSE, {"amount": 1}, auth="invalid"))
    assert r.status == 401


@pytest.mark.security
@defect("D-A2-11")
@case("API-SEC-08")
def test_unknown_api_route_is_404(api):
    r = api.call("GET", "/stock/no-such-endpoint", content_type=None)
    assert r.status == 404, f"{r.status} {r.text[:100]!r}"


@pytest.mark.security
@case("API-SEC-09", "FR-01")
def test_html_in_note_is_sanitised(api):
    r = api.add(KB, {"amount": 1, "note": "<b>ok</b><script>alert(1)</script>"})
    assert r.status == 200
    note = snapshot(api, KB)["entries"][0]["note"]
    assert "<script" not in note and "ok" in note
