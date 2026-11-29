# SonarQube report (generated in CI)

## Project measures

| Metric | Value |
|---|---|
| ncloc | 26286 |
| functions | 1912 |
| classes | 67 |
| files | 169 |
| complexity | 4467 |
| cognitive_complexity | 4378 |
| duplicated_lines_density | 13.6 |
| duplicated_lines | 4187 |
| duplicated_blocks | 326 |
| bugs | 15 |
| vulnerabilities | 3 |
| code_smells | 31 |
| security_hotspots | 0 |
| coverage | 0.0 |
| line_coverage | 0.0 |
| lines_to_cover | 577 |
| uncovered_lines | 577 |
| tests | None |
| test_failures | None |
| test_errors | None |
| sqale_index | 98 |
| sqale_debt_ratio | 0.0 |
| sqale_rating | 1.0 |
| reliability_rating | 5.0 |
| security_rating | 3.0 |
| security_review_rating | 1.0 |
| reliability_remediation_effort | 71 |
| security_remediation_effort | 50 |

## services/StockService.php

| Metric | Value |
|---|---|
| ncloc | 1585 |
| functions | 37 |
| classes | 1 |
| files | 1 |
| complexity | 253 |
| cognitive_complexity | 367 |
| duplicated_lines_density | 0.0 |
| duplicated_lines | 0 |
| duplicated_blocks | 0 |
| bugs | 0 |
| vulnerabilities | 0 |
| code_smells | 0 |
| security_hotspots | 0 |
| coverage | 0.0 |
| line_coverage | 0.0 |
| lines_to_cover | 577 |
| uncovered_lines | 577 |
| tests | None |
| test_failures | 0 |
| test_errors | 0 |
| sqale_index | 0 |
| sqale_debt_ratio | 0.0 |
| sqale_rating | 1.0 |
| reliability_rating | 1.0 |
| security_rating | 1.0 |
| security_review_rating | 1.0 |
| reliability_remediation_effort | 0 |
| security_remediation_effort | 0 |

## Quality gate

Status: **ERROR**

| Metric | Op | Threshold | Actual | Status |
|---|---|---|---|---|
| security_rating | GT | 3 | 3 | OK |
| sqale_rating | GT | 1 | 1 | OK |
| coverage | LT | 60 | 0.0 | ERROR |
| duplicated_lines_density | GT | 14 | 13.6 | OK |
| bugs | GT | 12 | 15 | ERROR |
| vulnerabilities | GT | 3 | 3 | OK |

## Open issues

types: CODE_SMELL=31, BUG=15, VULNERABILITY=3

severities: BLOCKER=32, MAJOR=17, INFO=0, MINOR=0, CRITICAL=0

Top rules: javascript:S2703 (29), css:S4649 (4), javascript:S3403 (3), php:S5911 (2), javascript:S8786 (2), php:S2077 (2), javascript:S9383 (2), php:S1764 (1), javascript:S1534 (1), php:S2245 (1), javascript:S2189 (1), javascript:S905 (1)

## Bugs and vulnerabilities

| Type | Severity | Rule | File:line | Message |
|---|---|---|---|---|
| BUG | BLOCKER | php:S5911 | helpers/WebhookRunner.php:33 | Create class "RequestException" in namespace or check correct import of class |
| BUG | MAJOR | css:S4649 | public/css/grocy.css:305 | Missing generic font family |
| BUG | MAJOR | css:S4649 | public/css/grocy_menu_layout.css:31 | Missing generic font family |
| BUG | MAJOR | css:S4649 | public/css/grocy_menu_layout.css:81 | Missing generic font family |
| BUG | MAJOR | css:S4649 | public/css/grocy_menu_layout.css:415 | Missing generic font family |
| BUG | MAJOR | javascript:S3403 | public/js/grocy.js:363 | Remove this "===" check; it will always be false. Did you mean to use "=="? |
| BUG | BLOCKER | javascript:S2189 | public/js/grocy.js:471 | 'repetitions' is not modified in this loop. |
| BUG | MAJOR | javascript:S9383 | public/js/grocy_uisound.js:5 | Promises must be awaited, end with a call to .catch, end with a call to .then with a rejection handler or be explicitly marked as ignored with the `void` operator. |
| BUG | MAJOR | javascript:S9383 | public/viewjs/components/camerabarcodescanner.js:93 | Promises must be awaited, end with a call to .catch, end with a call to .then with a rejection handler or be explicitly marked as ignored with the `void` operator. |
| BUG | MAJOR | javascript:S3403 | public/viewjs/purchase.js:257 | Remove this "!==" check; it will always be true. Did you mean to use "!="? |
| BUG | MAJOR | javascript:S3403 | public/viewjs/purchase.js:507 | Remove this "!==" check; it will always be true. Did you mean to use "!="? |
| BUG | MAJOR | javascript:S1534 | public/viewjs/stockreportspendings.js:36 | Duplicate name 'tooltips'. |
| BUG | MAJOR | javascript:S905 | public/viewjs/tasks.js:46 | Expected an assignment or function call and instead saw an expression. |
| VULNERABILITY | MAJOR | php:S2077 | services/ApplicationService.php:90 | Make sure that formatting this SQL query is safe here. |
| VULNERABILITY | MAJOR | php:S2077 | services/ApplicationService.php:94 | Make sure that formatting this SQL query is safe here. |
| VULNERABILITY | MAJOR | php:S2245 | services/DemoDataGeneratorService.php:463 | Make sure that using this pseudorandom number generator is safe here. |
| BUG | MAJOR | php:S1764 | services/FilesService.php:54 | Identical sub-expressions on both sides of operator "&&" |
| BUG | BLOCKER | php:S5911 | services/FilesService.php:70 | Create class "ImageResizeException" in namespace or check correct import of class |

## Code smells

| Severity | Rule | File:line | Message |
|---|---|---|---|
| BLOCKER | javascript:S2703 | public/js/extensions.js:1 | Add the "let", "const" or "var" keyword to this declaration of "EmptyElementWhenMatches" to make it explicit. |
| MAJOR | javascript:S8786 | public/js/extensions.js:33 | Simplify this regular expression to reduce its runtime, as it has super-linear performance due to backtracking. |
| BLOCKER | javascript:S2703 | public/js/extensions.js:36 | Add the "let", "const" or "var" keyword to this declaration of "GetUriParam" to make it explicit. |
| BLOCKER | javascript:S2703 | public/js/extensions.js:41 | Add the "let", "const" or "var" keyword to this declaration of "i" to make it explicit. |
| BLOCKER | javascript:S2703 | public/js/extensions.js:52 | Add the "let", "const" or "var" keyword to this declaration of "UpdateUriParam" to make it explicit. |
| BLOCKER | javascript:S2703 | public/js/extensions.js:59 | Add the "let", "const" or "var" keyword to this declaration of "RemoveUriParam" to make it explicit. |
| BLOCKER | javascript:S2703 | public/js/extensions.js:66 | Add the "let", "const" or "var" keyword to this declaration of "BoolVal" to make it explicit. |
| BLOCKER | javascript:S2703 | public/js/extensions.js:84 | Add the "let", "const" or "var" keyword to this declaration of "GetFileNameFromPath" to make it explicit. |
| BLOCKER | javascript:S2703 | public/js/extensions.js:89 | Add the "let", "const" or "var" keyword to this declaration of "GetFileExtension" to make it explicit. |
| BLOCKER | javascript:S2703 | public/js/extensions.js:102 | Add the "let", "const" or "var" keyword to this declaration of "FindObjectInArrayByPropertyValue" to make it explicit. |
| BLOCKER | javascript:S2703 | public/js/extensions.js:115 | Add the "let", "const" or "var" keyword to this declaration of "FindAllObjectsInArrayByPropertyValue" to make it explicit. |
| BLOCKER | javascript:S2703 | public/js/grocy.js:229 | Add the "let", "const" or "var" keyword to this declaration of "U" to make it explicit. |
| BLOCKER | javascript:S2703 | public/js/grocy.js:236 | Add the "let", "const" or "var" keyword to this declaration of "__t" to make it explicit. |
| BLOCKER | javascript:S2703 | public/js/grocy.js:261 | Add the "let", "const" or "var" keyword to this declaration of "__n" to make it explicit. |
| BLOCKER | javascript:S2703 | public/js/grocy.js:294 | Add the "let", "const" or "var" keyword to this declaration of "RefreshContextualTimeago" to make it explicit. |
| BLOCKER | javascript:S2703 | public/js/grocy.js:430 | Add the "let", "const" or "var" keyword to this declaration of "jsonData" to make it explicit. |
| BLOCKER | javascript:S2703 | public/js/grocy.js:471 | Add the "let", "const" or "var" keyword to this declaration of "i" to make it explicit. |
| BLOCKER | javascript:S2703 | public/js/grocy.js:544 | Add the "let", "const" or "var" keyword to this declaration of "ResizeResponsiveEmbeds" to make it explicit. |
| BLOCKER | javascript:S2703 | public/js/grocy.js:854 | Add the "let", "const" or "var" keyword to this declaration of "BootstrapComboboxDefaults" to make it explicit. |
| BLOCKER | javascript:S2703 | public/js/grocy_summernote.js:9 | Add the "let", "const" or "var" keyword to this declaration of "$img" to make it explicit. |
| BLOCKER | javascript:S2703 | public/viewjs/components/datetimepicker.js:34 | Add the "let", "const" or "var" keyword to this declaration of "value" to make it explicit. |
| BLOCKER | javascript:S2703 | public/viewjs/components/datetimepicker2.js:34 | Add the "let", "const" or "var" keyword to this declaration of "value" to make it explicit. |
| BLOCKER | javascript:S2703 | public/viewjs/components/locationpicker.js:42 | Add the "let", "const" or "var" keyword to this declaration of "possibleOptionElement" to make it explicit. |
| MAJOR | javascript:S8786 | public/viewjs/components/productamountpicker.js:128 | Simplify this regular expression to reduce its runtime, as it has super-linear performance due to backtracking. |
| BLOCKER | javascript:S2703 | public/viewjs/components/recipepicker.js:42 | Add the "let", "const" or "var" keyword to this declaration of "possibleOptionElement" to make it explicit. |
| BLOCKER | javascript:S2703 | public/viewjs/components/shoppinglocationpicker.js:42 | Add the "let", "const" or "var" keyword to this declaration of "possibleOptionElement" to make it explicit. |
| BLOCKER | javascript:S2703 | public/viewjs/consume.js:168 | Add the "let", "const" or "var" keyword to this declaration of "jsonData" to make it explicit. |
| BLOCKER | javascript:S2703 | public/viewjs/products.js:90 | Add the "let", "const" or "var" keyword to this declaration of "jsonData" to make it explicit. |
| BLOCKER | javascript:S2703 | public/viewjs/quantityunitform.js:15 | Add the "let", "const" or "var" keyword to this declaration of "redirectDestination" to make it explicit. |
| BLOCKER | javascript:S2703 | public/viewjs/stockentryform.js:20 | Add the "let", "const" or "var" keyword to this declaration of "price" to make it explicit. |
| BLOCKER | javascript:S2703 | public/viewjs/stockreportspendings.js:16 | Add the "let", "const" or "var" keyword to this declaration of "i" to make it explicit. |

## Cyclomatic complexity per function (StockService.php, rule php:S1541 threshold 1)

| Function | Line | Complexity |
|---|---|---|
| AddMissingProductsToShoppingList | 21 | 5 |
| AddOverdueProductsToShoppingList | 60 | 4 |
| AddExpiredProductsToShoppingList | 86 | 4 |
| AddProduct | 112 | 29 |
| AddProductToShoppingList | 307 | 5 |
| ClearShoppingList | 348 | 3 |
| ConsumeProduct | 365 | 24 |
| EditStockEntry | 526 | 5 |
| ExternalBarcodeLookup | 607 | 14 |
| GetCurrentStock | 692 | 2 |
| GetCurrentStockLocationContent | 707 | 2 |
| GetDueProducts | 725 | 2 |
| GetMissingProducts | 742 | 2 |
| GetProductDetails | 755 | 4 |
| GetProductIdFromBarcode | 821 | 4 |
| GetProductPriceHistory | 843 | 3 |
| GetProductStockEntries | 866 | 4 |
| GetLocationStockEntries | 889 | 2 |
| GetProductStockLocations | 899 | 2 |
| InventoryProduct | 915 | 11 |
| OpenProduct | 979 | 25 |
| RemoveProductFromShoppingList | 1163 | 6 |
| GetShoppinglistInPrintableStrings | 1189 | 15 |
| TransferProduct | 1272 | 25 |
| UndoBooking | 1485 | 22 |
| UndoTransaction | 1670 | 3 |
| MergeProducts | 1685 | 5 |
| CopyProduct | 1732 | 2 |
| CompactStockEntries | 1780 | 7 |
| LoadExternalBarcodeLookupPlugin | 1828 | 5 |
