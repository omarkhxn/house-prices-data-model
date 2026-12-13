# Data-quality report

**Result: 33 of 33 checks passed, 0 failed.** Self-test: 14 of 14 deliberate faults were caught.

Checks run on the exported CSVs in `model/`, the same files Power BI reads. A check counts problems; 0 means PASS.

## Table sizes

| Table | Rows |
|---|---:|
| dim_date | 1,096 |
| dim_location | 35 |
| dim_property_type | 4 |
| dim_tenure | 2 |
| dim_new_build | 2 |
| fact_sales | 303,284 |

## Checks

| ID | Group | What it checks | Problems | Result |
|---|---|---|---:|---|
| K01 | Keys | fact_sales: transaction_id is unique (the primary key) | 0 | **PASS** |
| K-dim_date | Keys | dim_date: date_key is unique and never null | 0 | **PASS** |
| K-dim_location | Keys | dim_location: location_key is unique and never null | 0 | **PASS** |
| K-dim_property_type | Keys | dim_property_type: property_type_key is unique and never null | 0 | **PASS** |
| K-dim_tenure | Keys | dim_tenure: tenure_key is unique and never null | 0 | **PASS** |
| K-dim_new_build | Keys | dim_new_build: new_build_key is unique and never null | 0 | **PASS** |
| K02 | Keys | dim_location: lad_code (the ONS code) is unique | 0 | **PASS** |
| K03 | Keys | dim_date: the date column is unique | 0 | **PASS** |
| R-date_key | Referential integrity | every fact_sales.date_key exists in dim_date (no orphan fact rows) | 0 | **PASS** |
| R-location_key | Referential integrity | every fact_sales.location_key exists in dim_location (no orphan fact rows) | 0 | **PASS** |
| R-property_type_key | Referential integrity | every fact_sales.property_type_key exists in dim_property_type (no orphan fact rows) | 0 | **PASS** |
| R-tenure_key | Referential integrity | every fact_sales.tenure_key exists in dim_tenure (no orphan fact rows) | 0 | **PASS** |
| R-new_build_key | Referential integrity | every fact_sales.new_build_key exists in dim_new_build (no orphan fact rows) | 0 | **PASS** |
| N01 | Completeness | fact_sales has no null in any column | 0 | **PASS** |
| V01 | Validity | every price is at least 10000 (the rule applied in the build) | 0 | **PASS** |
| V02 | Validity | no price above 20,000,000 (sanity ceiling) | 0 | **PASS** |
| D01 | Date dimension | dim_date has one row for every calendar day from 1 Jan of the first year to 31 Dec of the last | 0 | **PASS** |
| D02 | Date dimension | date_key equals the date written as yyyymmdd in every dim_date row | 0 | **PASS** |
| U-dim_location | No orphan dimension rows | every dim_location row is used by at least one sale | 0 | **PASS** |
| U-dim_property_type | No orphan dimension rows | every dim_property_type row is used by at least one sale | 0 | **PASS** |
| U-dim_tenure | No orphan dimension rows | every dim_tenure row is used by at least one sale | 0 | **PASS** |
| U-dim_new_build | No orphan dimension rows | every dim_new_build row is used by at least one sale | 0 | **PASS** |
| G01 | Geography | dim_location holds every ONS district of the region, and only those | 0 | **PASS** |
| G02 | Geography | no sale was dropped because its district is missing from the region map (build_summary step 5 = 0) | 0 | **PASS** |
| T01 | Totals reconcile | raw rows = rows now in fact_sales + every row the build dropped (build_summary) | 0 | **PASS** |
| T02 | Totals reconcile | fact row count = rows counted straight from the raw file with the same rules (independent query) | 0 | **PASS** |
| T03 | Totals reconcile | sum of price in the fact table = sum of price in the raw file with the same rules | 0 | **PASS** |
| T04 | Totals reconcile | sales count per year is the same in the fact table and the raw file (years that differ) | 0 | **PASS** |
| T05 | Totals reconcile | sales count per property type is the same in the fact table and the raw file (types that differ) | 0 | **PASS** |
| W01 | Method | the fixed-mix median in the findings SQL equals an independent exact-fraction recomputation in Python, for every district and the region (and equal weights give the plain median) | 0 | **PASS** |
| O01 | ONS reconciliation | my median price per district and year (2022, 2024) is within 2% of the ONS median, 35 districts (problems = district-years outside) | 0 | **PASS** |
| O02 | ONS reconciliation | my number of sales per district and year is within 5% of the ONS number of sales (problems = district-years outside) | 0 | **PASS** |
| S01 | Source quality | the raw file has no duplicate transaction ids | 0 | **PASS** |

## Self-test: does each check turn red when the data is wrong?

A copy of the model is broken on purpose, one fault at a time. The listed checks must fail.

| Fault injected | Checks that must fail | Checks that did fail | Caught? |
|---|---|---|---|
| duplicate a fact row | K01, T01, T02, T03, T04 | K01, T01, T02, T03, T04, T05 | YES |
| point a sale at a location that does not exist | R-location_key | R-location_key | YES |
| delete a date from dim_date | D01, R-date_key | D01, R-date_key, T04 | YES |
| set one price to 5 pounds | T03, V01 | T03, V01 | YES |
| delete one sale | T01, T02, T03, T04 | T01, T02, T03, T04, T05 | YES |
| blank a date key | N01, R-date_key | N01, R-date_key, T04 | YES |
| add a district nobody sold in | G01, U-dim_location | G01, U-dim_location | YES |
| repeat a key in dim_property_type | K-dim_property_type | K-dim_property_type, R-property_type_key, T05 | YES |
| raise every price by 10 percent | O01, T03 | O01, T03 | YES |
| delete 1,000 of Preston's sales | O02, T01, T02, T03 | O01, O02, T01, T02, T03, T04, T05 | YES |
| make build_summary say 7 sales were dropped for a missing district | G02, T01 | G02, T01 | YES |
| change one price (count stays right) | T03 | T03 | YES |
| known-bad method: weighted median accumulated from the top price down | W01 | W01 | YES |
| real broken build: empty alias file, so 8,297 Cumbria sales are dropped | G02, T02, T03 | G02, O01, O02, T02, T03, T04, T05 | YES |

## Where every raw row went

| Step | Rows |
|---|---:|
| 1 raw rows read | 380,162 |
| 2 dropped: category B (non-standard sale) | 76,867 |
| 3 dropped: price under 10000 | 11 |
| 4 dropped: record status not A | 0 |
| 5 dropped: district not in region map | 0 |
| 6 fact_sales rows | 303,284 |
