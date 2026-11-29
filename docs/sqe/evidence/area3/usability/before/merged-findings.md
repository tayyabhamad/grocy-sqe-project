# Merged findings — before (16 distinct issues; both tools 9, axe only 4, Lighthouse only 3)

| # | Rule / audit | Element (selector, examples) | Screens | axe nodes | LH items | Tool(s) | WCAG | Priority |
|---|---|---|---|---|---|---|---|---|
| 1 | `link-name` | `.navbar-brand`<br>`.dropdown.nav-item:nth-child(2) > .dropdown-toggle[data-toggle="dropdown"][href="#"]`<br>`.dropdown.nav-item:nth-child(3) > .dropdown-toggle[data-toggle="dropdown"][href="#"]` | all audited screens (layout) | 27 | 27 | Lighthouse + axe | 2.4.4 Link Purpose (In Context) (A); 4.1.2 Name, Role, Value (A) | P1 |
| 2 | `select-name` | `#specific_stock_entry`<br>`div.col-12 > form#consume-form > div.form-group > select#specific_stock_entry`<br>`#product-filter` | consume, stockjournal, stockoverview, stockoverview-clerk | 12 | 12 | Lighthouse + axe | 4.1.2 Name, Role, Value (A) | P1 |
| 3 | `button-name` | `#clear-filter-button`<br>`#stock-booking-2-row > .fit-content.border-right > .d-inline-block.dropdown > .btn-light.text-secondary.btn-xs`<br>`#stock-booking-1-row > .fit-content.border-right > .d-inline-block.dropdown > .btn-light.text-secondary.btn-xs` | stockjournal, stockoverview, stockoverview-clerk | 11 | 11 | Lighthouse + axe | 4.1.2 Name, Role, Value (A) | P1 |
| 4 | `label` | `#product_id_text_input`<br>`.datetimepicker-input`<br>`#shopping_location_id_text_input` | purchase, consume | 6 | 6 | Lighthouse + axe | 4.1.2 Name, Role, Value (A) | P1 |
| 5 | `color-contrast` | `a[href$="recipes"] > .nav-link-text`<br>`#meal-plan-nav-link > .nav-link-text`<br>`.permission-EQUIPMENT > .nav-link.discrete-link > .nav-link-text` | all audited screens (layout) | 39 | 39 | Lighthouse + axe | 1.4.3 Contrast (Minimum) (AA) | P2 |
| 6 | `image-alt` | `img[width="114"]`<br>`body.fixed-nav > nav#mainNav > a.navbar-brand > img` | all audited screens (layout) | 5 | 5 | Lighthouse + axe | 1.1.1 Non-text Content (A) | P2 |
| 7 | `landmark-one-main` | `html` | all audited screens (layout) | 5 | 5 | Lighthouse + axe | 2.4.1 Bypass Blocks (A); 1.3.1 Info and Relationships (A) | P2 |
| 8 | `region` | `h2`<br>`label[for="product_id"]`<br>`#product_id_text_input` | all audited screens (layout) | 134 | 0 | axe | 2.4.1 Bypass Blocks (A); 1.3.1 Info and Relationships (A) | P3 |
| 9 | `empty-table-header` | `.dataTables_scrollHeadInner > table > thead > tr > .sorting_disabled[data-column-index="0"][aria-label="\a \9 \9 \9 \9 \9 "]`<br>`#stock-journal-table > thead > tr > .sorting_disabled[data-column-index="0"][aria-label="\a \9 \9 \9 \9 \9 "]`<br>`.dataTables_scrollHeadInner > table > thead > tr > .sorting_disabled[aria-label="\a \9 \9 \9 \9 \9 "][data-column-index="0"]` | stockjournal, stockoverview, stockoverview-clerk | 6 | 0 | axe | 1.3.1 Info and Relationships (A) | P3 |
| 10 | `list` | `.navbar-sidenav`<br>`body.fixed-nav > nav#mainNav > div#sidebarResponsive > ul.navbar-nav` | all audited screens (layout) | 5 | 5 | Lighthouse + axe | 1.3.1 Info and Relationships (A) | P3 |
| 11 | `page-has-heading-one` | `html` | all audited screens (layout) | 5 | 0 | axe | 1.3.1 Info and Relationships (A); 2.4.6 Headings and Labels (AA) | P3 |
| 12 | `empty-heading` | `h3` | purchase, consume | 2 | 0 | axe | 1.3.1 Info and Relationships (A) | P3 |
| 13 | `heading-order` | `h5`<br>`div.col-12 > div.card > div.card-body > h5.mt-3` | purchase, consume | 2 | 2 | Lighthouse + axe | 1.3.1 Info and Relationships (A) | P3 |
| 14 | `td-has-header` | `div.col-sm-12 > div.dataTables_scroll > div.dataTables_scrollBody > table#stock-journal-table`<br>`div.col-sm-12 > div.dataTables_scroll > div.dataTables_scrollBody > table#stock-overview-table` | stockjournal, stockoverview, stockoverview-clerk | 0 | 3 | Lighthouse | 1.3.1 Info and Relationships (A) | P3 |
| 15 | `is-crawlable` |  | all audited screens (layout) | 0 | 10 | Lighthouse | — | P3 (accepted) |
| 16 | `meta-description` |  | all audited screens (layout) | 0 | 5 | Lighthouse | — | P3 (accepted) |
