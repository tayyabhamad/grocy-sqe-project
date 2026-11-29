# Generated-data diff: `stock-workflows.openapi.yaml` -> `stock-workflows.changed.openapi.yaml`

Cases: 246 -> 250 (added 8, removed 4, changed 0)

| Change | Case id | Value | Valid | Expected status | Class |
|---|---|---|---|---|---|
| added | API-EP-ADD-AMT-I-VERY-LARGE-AMOUNT | `1e+300` | False | 400 | very-large-amount violates maximum 1000 |
| added | API-EP-ADD-AMT-I-ABOVE-RANGE | `1001.0` | False | 400 | above-range  |
| added | API-BVA-ADD-AMT-MAX-BELOW | `999.99` | True | 200 | max-incl 1000: below  |
| added | API-BVA-ADD-AMT-MAX-AT | `1000.0` | True | 200 | max-incl 1000: at  |
| added | API-BVA-ADD-AMT-MAX-ABOVE | `1000.01` | False | 400 | max-incl 1000: above  |
| added | API-BVA-ADD-PRICE-XMIN-BELOW | `-0.01` | False | 400 | min-excl 0: below  |
| added | API-BVA-ADD-PRICE-XMIN-AT | `0.0` | False | 400 | min-excl 0: at  |
| added | API-BVA-ADD-PRICE-XMIN-ABOVE | `0.01` | True | 200 | min-excl 0: above  |
| removed | API-EP-ADD-AMT-V-VERY-LARGE-AMOUNT | `1e+300` | True | 200 | very-large-amount |
| removed | API-BVA-ADD-PRICE-MIN-BELOW | `-0.01` | False | 400 | min-incl 0: below |
| removed | API-BVA-ADD-PRICE-MIN-AT | `0.0` | True | 200 | min-incl 0: at |
| removed | API-BVA-ADD-PRICE-MIN-ABOVE | `0.01` | True | 200 | min-incl 0: above |
