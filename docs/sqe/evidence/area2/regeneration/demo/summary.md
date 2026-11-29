# Rerun against the changed spec

pytest exit code: 1

Outcomes: failed 5, passed 175, xfailed 71

## Tests that are now RED

| Test case | Outcome | New / changed case? | Reason (recorded by the runner) |
|---|---|---|---|
| API-EP-ADD-AMT-I-VERY-LARGE-AMOUNT | failed | added | status 200 != expected 400; body: [{"id":3,"product_id":1,"amount":1.0e+300,"best_before_date":"2999-12-31","purchased_date":"2026-11-29","used_date":null,"spoiled":0,"stock_id":"6b0bf9884ba31","transaction_type":"purchase","price":null,"undone":0,"undone_time |
| API-EP-ADD-AMT-I-ABOVE-RANGE | failed | added | status 200 != expected 400; body: [{"id":3,"product_id":1,"amount":1001,"best_before_date":"2999-12-31","purchased_date":"2026-11-29","used_date":null,"spoiled":0,"stock_id":"6b0bf98e84157","transaction_type":"purchase","price":null,"undone":0,"undone_timestam |
| API-BVA-ADD-AMT-MAX-ABOVE | failed | added | status 200 != expected 400; body: [{"id":3,"product_id":1,"amount":1000.01,"best_before_date":"2999-12-31","purchased_date":"2026-11-29","used_date":null,"spoiled":0,"stock_id":"6b0bf991391c5","transaction_type":"purchase","price":null,"undone":0,"undone_times |
| API-BVA-ADD-PRICE-XMIN-BELOW | failed | added | status 200 != expected 400; body: [{"id":3,"product_id":1,"amount":2,"best_before_date":"2999-12-31","purchased_date":"2026-11-29","used_date":null,"spoiled":0,"stock_id":"6b0bf9a8ba341","transaction_type":"purchase","price":-0.01,"undone":0,"undone_timestamp" |
| API-BVA-ADD-PRICE-XMIN-AT | failed | added | status 200 != expected 400; body: [{"id":3,"product_id":1,"amount":2,"best_before_date":"2999-12-31","purchased_date":"2026-11-29","used_date":null,"spoiled":0,"stock_id":"6b0bf9a94d5e5","transaction_type":"purchase","price":0,"undone":0,"undone_timestamp":nul |

## Added / changed cases that stay green

* API-BVA-ADD-AMT-MAX-BELOW
* API-BVA-ADD-AMT-MAX-AT
* API-BVA-ADD-PRICE-XMIN-ABOVE
