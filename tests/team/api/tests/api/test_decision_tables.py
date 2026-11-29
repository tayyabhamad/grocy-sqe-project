"""Decision tables at API level: BR-02 (default due date) and BR-03 (tare weight).

BR-02 is tested EXHAUSTIVELY: 3 location states x 4 freezing-day values x 3 default-day values
= 36 combinations (+2 extra rows). The expected value comes from an oracle written from the rule
text in 00-test-basis.md, not from the code. Each row creates its own product (admin API),
purchases 1 unit WITHOUT best_before_date and reads the stock entry back.
"""
import datetime as dt
import itertools

import pytest

from support.client import Api, snapshot
from support.marks import case, defect

NEVER = "2999-12-31"
LOCATIONS = {"none": None, "non-freezer": 3, "freezer": 5}      # 3 = Warehouse, 5 = Freezer (is_freezer=1)
FREEZING_DAYS = [-1, 0, 30, -2]                                    # -1 / >=0 (0, 30) / < -1
DEFAULT_DAYS = [-1, 0, 7]                                          # -1 / 0 / > 0


def br02_oracle(today, location, freezing, default):
    """BR-02 as written: freezer rule first, then default_best_before_days."""
    t = dt.date.fromisoformat(today)
    if location == "freezer" and freezing >= -1:
        return NEVER if freezing == -1 else (t + dt.timedelta(days=freezing)).isoformat()
    if default == -1:
        return NEVER
    if default > 0:
        return (t + dt.timedelta(days=default)).isoformat()
    return today


def br02_rule(location, freezing, default):
    if location == "freezer" and freezing >= -1:
        return "R1 never (freezer, freezing=-1)" if freezing == -1 else "R2 today+freezing"
    return {-1: "R3 never (default=-1)", 0: "R5 today (default=0)"}.get(default, "R4 today+default")


BR02_ROWS = list(itertools.product(LOCATIONS, FREEZING_DAYS, DEFAULT_DAYS))


def make_product(name, default, freezing, location_id=3):
    admin = Api(role="admin", purpose="fixture")
    r = admin.call("POST", "/objects/products", json_body={
        "name": name, "location_id": location_id, "qu_id_purchase": 2, "qu_id_stock": 2, "qu_id_consume": 2,
        "qu_id_price": 2, "default_best_before_days": default, "default_best_before_days_after_freezing": freezing})
    assert r.status == 200, r
    return int(r.body["created_object_id"])


@pytest.mark.decision_table
@pytest.mark.parametrize("location,freezing,default", [
    pytest.param(*row, id=f"API-DT-BR02-{i:02d}", marks=case(f"API-DT-BR02-{i:02d}", "BR-02", "FR-02"))
    for i, row in enumerate(BR02_ROWS, 1)])
def test_br02_default_due_date(api, location, freezing, default):
    idx = BR02_ROWS.index((location, freezing, default)) + 1
    pid = make_product(f"SQE DT {idx}", default, freezing)
    body = {"amount": 1}
    if LOCATIONS[location] is not None:
        body["location_id"] = LOCATIONS[location]
    before = snapshot(api, pid)
    r = api.add(pid, body)
    after = snapshot(api, pid)
    assert r.status == 200, r
    today = r.body[0]["purchased_date"]                  # server's today (PHP time zone)
    expected = br02_oracle(today, location, freezing, default)
    assert r.body[0]["best_before_date"] == expected, br02_rule(location, freezing, default)
    assert [e["best_before_date"] for e in after["entries"]] == [expected]     # read back the stock entry
    assert after["stock_amount"] == before["stock_amount"] + 1
    assert after["booking_count"] == before["booking_count"] + 1


@pytest.mark.decision_table
@case("API-DT-BR02-X1", "BR-02", "FR-01")
def test_br02_explicit_due_date_overrides_every_rule(api):
    pid = make_product("SQE DT X1", 7, 30)
    r = api.add(pid, {"amount": 1, "location_id": 5, "best_before_date": "2031-01-01"})
    assert r.status == 200 and r.body[0]["best_before_date"] == "2031-01-01"
    assert snapshot(api, pid)["entries"][0]["best_before_date"] == "2031-01-01"


@pytest.mark.decision_table
@case("API-DT-BR02-X2", "BR-02")
def test_br02_location_omitted_default_location_is_freezer(api):
    """Rule says 'a location is GIVEN': with no location the freezer rule must not apply, even though the
    entry is stored in the product's default location (the Freezer). Passes as specified; the risk is
    reported as weakness W-05 in docs/sqe/area2/endpoint-weaknesses.md."""
    pid = make_product("SQE DT X2", 5, -1, location_id=5)
    r = api.add(pid, {"amount": 1})
    assert r.status == 200
    today = r.body[0]["purchased_date"]
    assert r.body[0]["best_before_date"] == br02_oracle(today, "none", -1, 5)
    assert int(snapshot(api, pid)["entries"][0]["location_id"]) == 5


# ----------------------------------------------------------------------------- BR-03 tare weight
FLOUR, KEYBOARD, MOUSE = 5, 1, 2       # flour: tare 200 g, net stock 1000 g (gross 1200 g)
BR03 = [
    # id, op, product, body, expected status, expected stock after (None = unchanged), rule
    ("P1", "add", FLOUR, {"amount": 1199}, 400, None, "tare: gross < tare+stock -> reject"),
    ("P2", "add", FLOUR, {"amount": 1200}, 400, None, "tare: gross = tare+stock -> reject"),
    ("P3", "add", FLOUR, {"amount": 1201}, 200, 1001, "tare: gross > tare+stock -> post gross-tare-stock = 1"),
    ("P4", "add", FLOUR, {"amount": 1500}, 200, 1300, "tare: post 300"),
    ("P5", "add", KEYBOARD, {"amount": 5}, 200, 5, "no tare: amount posted as sent"),
    ("C1", "consume", FLOUR, {"amount": 199}, 400, None, "tare: gross < tare -> reject"),
    ("C2", "consume", FLOUR, {"amount": 200}, 200, 0, "tare: gross = tare -> container empty, consume all 1000"),
    ("C3", "consume", FLOUR, {"amount": 1100}, 200, 900, "tare: consume current gross - new gross = 100"),
    ("C4", "consume", FLOUR, {"amount": 1300}, 400, None, "tare: new gross > current gross -> nothing to consume, reject"),
    ("C5", "consume", FLOUR, {"amount": 1200}, 400, None, "tare: new gross = current gross -> zero consume, reject"),
    ("C6", "consume", FLOUR, {"amount": 100, "exact_amount": True}, 200, 900, "tare + exact: consume net 100"),
    ("C7", "consume", FLOUR, {"amount": 1000, "exact_amount": True}, 200, 0, "tare + exact: consume all"),
    ("C8", "consume", FLOUR, {"amount": 1001, "exact_amount": True}, 400, None, "tare + exact: more than stock -> reject"),
    ("C9", "consume", MOUSE, {"amount": 1, "exact_amount": True}, 200, 4, "no tare: exact flag has no effect"),
]


def _br03_param(row):
    marks = [case(f"API-DT-BR03-{row[0]}", "BR-03", "FR-04" if row[1] == "add" else "FR-05")]
    if row[0] == "C4":
        marks = [pytest.mark.known_defect("D-A2-07"),
                 pytest.mark.xfail(strict=True, reason="D-A2-07: abs() turns a gross increase into a consumption")] + marks
    return pytest.param(*row, id=f"API-DT-BR03-{row[0]}", marks=marks)


@pytest.mark.decision_table
@pytest.mark.parametrize("rid,op,pid,body,status,stock_after,rule", [_br03_param(r) for r in BR03])
def test_br03_tare_weight(api, rid, op, pid, body, status, stock_after, rule):
    before = snapshot(api, pid)
    r = api.add(pid, body) if op == "add" else api.consume(pid, body)
    after = snapshot(api, pid)
    assert r.status == status, f"{rule}: got {r}"
    if status >= 400:
        assert r.error_message
        assert after["stock_amount"] == before["stock_amount"] and after["booking_count"] == before["booking_count"]
    else:
        assert after["stock_amount"] == pytest.approx(stock_after), rule
        assert after["entry_total"] == pytest.approx(stock_after)
        assert after["booking_count"] == before["booking_count"] + len(r.body)
