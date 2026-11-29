"""BR-04 state-transition tests: a booking is Active (undone=0) or Undone (undone=1).

  Active  --undo booking / undo transaction-->  Undone            (allowed, ST-01/03/06/08)
  Undone  --undo booking / undo transaction-->  rejected 400      (ST-02, ST-06b, ST-07)
  Active (+ later dependent booking) --undo-->  rejected 400      (ST-04 consume = A-02, ST-05 correlated)
  Active  --undo by clerk-->                    rejected 403      (ST-10)
  (none)  --undo-->                             rejected 400      (ST-11)
Every step reads back the booking, the product stock and the journal.
"""
import pytest

from support.client import Api, snapshot
from support.marks import case, defect

pytestmark = pytest.mark.state_transition
KB = 1  # SQE Keyboard, stock 0 at start


def purchase(api, amount=10, **extra):
    r = api.add(KB, {"amount": amount, "location_id": 3, **extra})
    assert r.status == 200, r
    return r.body[0]


def state_of(api, booking_id):
    b = api.readback().booking(booking_id)
    assert b.status == 200, b
    return "Undone" if int(b.body["undone"]) == 1 else "Active"


@case("API-ST-01", "BR-04", "FR-09")
def test_active_purchase_to_undone(api):
    b = purchase(api)
    assert state_of(api, b["id"]) == "Active" and snapshot(api, KB)["stock_amount"] == 10
    r = api.undo_booking(b["id"])
    assert r.status == 204 and r.text == ""
    after = snapshot(api, KB)
    assert state_of(api, b["id"]) == "Undone"
    assert api.readback().booking(b["id"]).body["undone_timestamp"]
    assert after["stock_amount"] == 0 and after["entries"] == []
    assert after["booking_count"] == 1          # the booking is kept (journal), only flagged


@case("API-ST-02", "BR-04", "FR-09")
def test_undone_booking_cannot_be_undone_again(api):
    b = purchase(api)
    assert api.undo_booking(b["id"]).status == 204
    before = snapshot(api, KB)
    r = api.undo_booking(b["id"])
    assert r.status == 400 and r.error_message == "Booking does not exist or was already undone"
    after = snapshot(api, KB)
    assert state_of(api, b["id"]) == "Undone"
    assert after["stock_amount"] == before["stock_amount"] == 0 and after["bookings"] == before["bookings"]


@case("API-ST-03", "BR-04", "FR-09", "FR-05")
def test_active_consume_to_undone_restores_stock(api):
    purchase(api)
    c = api.consume(KB, {"amount": 4})
    assert c.status == 200 and snapshot(api, KB)["stock_amount"] == 6
    r = api.undo_booking(c.body[0]["id"])
    assert r.status == 204
    assert state_of(api, c.body[0]["id"]) == "Undone"
    after = snapshot(api, KB)
    assert after["stock_amount"] == 10 and after["entry_total"] == 10


# D-A2-08 fixed (UndoBooking fix PR): this test used @defect("D-A2-08") = xfail(strict=True) until then.
@case("API-ST-04", "BR-04", "FR-09")
def test_purchase_with_dependent_consume_cannot_be_undone(api):
    """A-02: the consume (later booking on the same stock entry) depends on the purchase."""
    p = purchase(api)
    assert api.consume(KB, {"amount": 4}).status == 200
    r = api.undo_booking(p["id"])
    after = snapshot(api, KB)
    assert r.status == 400, f"undo allowed ({r.status}); stock now {after['stock_amount']}"
    assert "subsequent dependent bookings" in (r.error_message or "")
    assert after["stock_amount"] == 6 and state_of(api, p["id"]) == "Active"


@case("API-ST-05", "BR-04", "FR-09")
def test_purchase_with_correlated_later_booking_cannot_be_undone(api):
    """The guard that DOES exist: a later booking with a correlation_id (stock-entry edit) blocks the undo."""
    p = purchase(api)
    entry = api.readback().entries(KB).body[0]
    edit = api.call("PUT", "/stock/entry/{entryId}", {"entryId": entry["id"]},
                    {"amount": 8, "best_before_date": entry["best_before_date"], "location_id": 3, "price": 1,
                     "open": False, "purchased_date": entry["purchased_date"]})
    assert edit.status == 200, edit
    before = snapshot(api, KB)
    r = api.undo_booking(p["id"])
    assert r.status == 400 and r.error_message == "Booking has subsequent dependent bookings, undo not possible"
    after = snapshot(api, KB)
    assert after["stock_amount"] == before["stock_amount"] == 8 and state_of(api, p["id"]) == "Active"


@case("API-ST-06", "BR-04", "FR-09")
def test_undo_transaction_then_again(api):
    p = purchase(api)
    r = api.undo_transaction(p["transaction_id"])
    assert r.status == 204
    tx = api.readback().transaction(p["transaction_id"])
    assert tx.status == 200 and all(int(b["undone"]) == 1 for b in tx.body)
    assert snapshot(api, KB)["stock_amount"] == 0
    r2 = api.undo_transaction(p["transaction_id"])
    assert r2.status == 400 and r2.error_message == "This transaction was not found or already undone"
    assert snapshot(api, KB)["stock_amount"] == 0


@case("API-ST-07", "BR-04", "FR-09")
def test_undo_booking_of_undone_transaction(api):
    p = purchase(api)
    assert api.undo_transaction(p["transaction_id"]).status == 204
    r = api.undo_booking(p["id"])
    assert r.status == 400 and r.error_message == "Booking does not exist or was already undone"
    assert snapshot(api, KB)["stock_amount"] == 0


@case("API-ST-08", "BR-04", "FR-09", "FR-05")
def test_partially_undone_transaction_then_undo_rest(api):
    purchase(api, 5, best_before_date="2029-01-01")
    purchase(api, 5, best_before_date="2030-01-01")
    c = api.consume(KB, {"amount": 7})
    assert c.status == 200 and len(c.body) == 2 and len({b["transaction_id"] for b in c.body}) == 1
    assert api.undo_booking(c.body[1]["id"]).status == 204          # 2 of the 7 restored
    assert snapshot(api, KB)["stock_amount"] == 5
    assert api.undo_transaction(c.body[0]["transaction_id"]).status == 204   # the remaining booking
    after = snapshot(api, KB)
    assert after["stock_amount"] == 10
    assert all(state_of(api, b["id"]) == "Undone" for b in c.body)


@case("API-ST-10", "BR-04", "FR-10")
def test_clerk_cannot_undo(api):
    p = purchase(api)
    before = snapshot(api, KB)
    for r in (api.as_role("clerk").undo_booking(p["id"]), api.as_role("clerk").undo_transaction(p["transaction_id"])):
        assert r.status == 403 and r.error_message == "Permission missing: STOCK_EDIT"
    after = snapshot(api, KB)
    assert state_of(api, p["id"]) == "Active" and after["stock_amount"] == before["stock_amount"] == 10


@case("API-ST-11", "BR-04")
def test_undo_non_existing_booking(api):
    before = snapshot(api, KB)
    r = api.undo_booking(999999)
    assert r.status == 400 and r.error_message == "Booking does not exist or was already undone"
    assert snapshot(api, KB)["bookings"] == before["bookings"]
