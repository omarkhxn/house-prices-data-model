# Data model: HM Land Registry house sales, North West England, 2022 to 2024

**Business question the model serves:** where are house prices rising fastest, and for which property types?

The model is a **star schema**: one fact table of sales in the middle, small dimension tables around it that describe each sale (when, where, what kind of home). Power BI reads six CSV files from `model/`. Everything in this document is produced by `run_all.py`.

## Schema diagram

```mermaid
erDiagram
    dim_date ||--o{ fact_sales : "date_key"
    dim_location ||--o{ fact_sales : "location_key"
    dim_property_type ||--o{ fact_sales : "property_type_key"
    dim_tenure ||--o{ fact_sales : "tenure_key"
    dim_new_build ||--o{ fact_sales : "new_build_key"

    fact_sales {
        text transaction_id PK "Land Registry sale id"
        int date_key FK
        int location_key FK
        int property_type_key FK
        int tenure_key FK
        int new_build_key FK
        int price "pounds paid"
    }
    dim_date {
        int date_key PK "yyyymmdd"
        date date "one row per day"
        int year
        text quarter_name
        text month_name
        text year_month "2024-03"
    }
    dim_location {
        int location_key PK
        text lad_code "ONS code, unique"
        text district_name
        text region_name
    }
    dim_property_type {
        int property_type_key PK
        text property_type_name "Detached, Semi, Terraced, Flat"
        text property_group "House or Flat"
    }
    dim_tenure {
        int tenure_key PK
        text tenure_name "Freehold, Leasehold"
    }
    dim_new_build {
        int new_build_key PK
        text new_build_name "New build or Existing"
    }
```

Read `||--o{` as "one to many": one row in the dimension is linked to many rows in the fact table.

## Grain of the fact table

**One row = one registered residential sale** (one Land Registry transaction), for standard sales only, in the 35 North West districts, from 1 Jan 2022 to 31 Dec 2024.

Once the grain is stated in one sentence, every measure is easy to reason about: `COUNTROWS(fact_sales)` is the number of sales, and `SUM(price)` is money paid.

## Tables, keys and columns

| Table | Role | Grain (one row per) | Primary key | Foreign keys | Main columns |
|---|---|---|---|---|---|
| `fact_sales` | Fact | registered sale | `transaction_id` (unique id from Land Registry) | `date_key`, `location_key`, `property_type_key`, `tenure_key`, `new_build_key` | `price` |
| `dim_date` | Dimension | calendar day (1 Jan 2022 to 31 Dec 2024, no gaps) | `date_key` (the number yyyymmdd, e.g. 20240315) | none | `date`, `year`, `quarter_name`, `month_name`, `year_month`, `month_start_date`, `day_name` |
| `dim_location` | Dimension | ONS local authority district in the North West | `location_key` (1 to 35); natural key `lad_code` (ONS code) | none | `district_name`, `region_name` |
| `dim_property_type` | Dimension | property type | `property_type_key` | none | `property_type_name`, `property_group` |
| `dim_tenure` | Dimension | tenure | `tenure_key` | none | `tenure_name` (Freehold, Leasehold) |
| `dim_new_build` | Dimension | new build or existing | `new_build_key` | none | `new_build_name` |

Row counts are in `checks/quality_report.md` (they are produced by code, so they cannot go out of date).

## Relationships in Power BI

| From (many side) | To (one side) | Cardinality | Filter direction | Active |
|---|---|---|---|---|
| `fact_sales[date_key]` | `dim_date[date_key]` | many to one | dimension filters fact (single) | yes |
| `fact_sales[location_key]` | `dim_location[location_key]` | many to one | single | yes |
| `fact_sales[property_type_key]` | `dim_property_type[property_type_key]` | many to one | single | yes |
| `fact_sales[tenure_key]` | `dim_tenure[tenure_key]` | many to one | single | yes |
| `fact_sales[new_build_key]` | `dim_new_build[new_build_key]` | many to one | single | yes |

Single direction means: picking "2024" in a date slicer filters the sales, but picking sales never changes which dates appear in the slicer. That is the safe default and avoids ambiguous filter paths.

## Design decisions (and why)

1. **Star schema, not one wide table.** Descriptions such as the district name or the month name are stored once, not 303,284 times. Slicers read small tables and are fast. One `dim_date` is shared by every date measure. A new attribute (for example council tax band) is one more dimension, not a rewrite.
2. **Surrogate integer keys** (`location_key` and so on) join the tables. Integers are small and fast, and they do not change if ONS renames a district. The ONS code `lad_code` is kept in the dimension as the natural key.
3. **The date key is yyyymmdd.** It is human readable, sorts correctly, and needs no lookup to understand.
4. **Date table has no gaps and is marked as the date table** (`dataCategory: Time`, `date` is the key column). Time-intelligence functions such as `SAMEPERIODLASTYEAR` need that.
5. **Descriptive columns are sorted by their number** (month_name by month_number, property_type_name by its key), so charts show January before April, and Detached before Flat.
6. **Only standard sales** (Land Registry category A) are in the fact table. Category B (repossessions, some buy-to-let sales, transfers to companies) are not market prices. The removed rows are counted in `checks/build_summary.json`.
7. **Prices under £10,000 were removed** (a few nominal transfers). The rule is in `sql/04_fact_sales.sql` and the count is in `checks/build_summary.json`, not hidden.
8. **No postcode or address in the model.** Not needed for the question, and safer to publish.
9. **Old Cumbria district names are mapped** to the new ONS districts through `data/reference/district_aliases.csv`. Without it, sales before April 2023 in Cumbria would vanish at the join. Two checks guard this: G02 (no sale dropped for a missing district, build-summary step 5 must be 0) and the totals checks T02 to T05 (the fact table must match an independent count of the raw file). T01 would not catch it, because it adds the dropped rows back in. I proved this by building the model with an empty alias file: G02, T02 and T03 turn red (`checks/quality_report.md`, self-test).
10. **Implicit measures are discouraged** (`discourageImplicitMeasures`). Every number on the report comes from a named DAX measure written once, so two visuals can never disagree about what "median price" means.
11. **Measures live in `fact_sales`** in display folders. (Many teams use a separate empty "Measures" table. That is a style choice, not a requirement.)
12. **`dim_tenure` and `dim_new_build` are kept and used.** Both are slicers on the report. New build matters for the question: new builds sell for much more than existing homes, and one district's new-build share is large (`REPORT.md`, finding 3). Tenure (freehold or leasehold) is the weaker of the two; I kept it because it is the natural split of flats and it costs one small table.

## DAX measures

Eleven measures. They are defined once in `scripts/measures.py` and written into the Power BI model and into this file, so they cannot drift apart. The SQL that gives the same numbers is in `sql/10_findings.sql`, and `checks/EXPECTED_NUMBERS.md` lists the values to expect.

`Price Growth Fixed Mix %` is the one that answers the business question. The DAX is long because DAX has no weighted median function: it builds a table of every distinct (type, price) of the last year's sales with a weight, adds up a running weight, and picks the price where half the weight is reached. The SQL version in `sql/10_findings.sql` (`district_growth_fixed_mix`) gives the numbers to expect, and check W01 recomputes it in Python. I have not run the DAX in Power BI Desktop.

Two ideas explain most of them. **Filter context:** every visual cell (a bar, a table row, a card) has a set of filters from slicers, rows and columns, and a measure is calculated inside that set. **CALCULATE:** changes the filter context for one calculation, for example "same dates, one year earlier" or "all districts".

<!-- MEASURES:START -->
### 1. Sales Count

```dax
Sales Count =
    COUNTROWS ( fact_sales )
```

- **In plain English:** How many sales are in the current filter. Each row of the fact table is one sale, so counting rows counts sales.
- **Why it exists:** The base number. Without it a median or an average has no context (a median of 12 sales is weak evidence).
- **Format:** `#,0`. **Display folder:** 1 Volume

### 2. Total Sales Value

```dax
Total Sales Value =
    SUM ( fact_sales[price] )
```

- **In plain English:** All the money paid in the sales in the current filter.
- **Why it exists:** Shows market size. It is the numerator of Average Price, so building it once means one definition of 'value'.
- **Format:** `£#,0`. **Display folder:** 1 Volume

### 3. Average Price

```dax
Average Price =
    DIVIDE ( [Total Sales Value], [Sales Count] )
```

- **In plain English:** Total value divided by number of sales (the mean).
- **Why it exists:** The number most people expect, kept next to the median to show the gap. Big sales pull the mean up. DIVIDE avoids a divide-by-zero error.
- **Format:** `£#,0`. **Display folder:** 2 Price

### 4. Median Price

```dax
Median Price =
    MEDIAN ( fact_sales[price] )
```

- **In plain English:** The middle price: half of the sales were cheaper and half dearer.
- **Why it exists:** The headline price measure. House prices are skewed by a few very expensive sales, so the median is the fair 'typical' price. The ONS house price statistics for small areas (HPSSA) also report the median, which is why I can check my numbers against them (checks/ons_reconciliation.md). The UK House Price Index uses a different average, a geometric mean of hedonic-regression predicted prices, so it is not directly comparable.
- **Format:** `£#,0`. **Display folder:** 2 Price

### 5. Median Price PY

```dax
Median Price PY =
    IF (
        HASONEVALUE ( dim_date[year] ),
        CALCULATE ( [Median Price], SAMEPERIODLASTYEAR ( dim_date[date] ) )
    )
```

- **In plain English:** The median price for the same dates one year earlier. Shows only when one year is in context.
- **Why it exists:** Helper for the year-on-year change. CALCULATE changes the filter on dates, SAMEPERIODLASTYEAR shifts it back 12 months. HASONEVALUE is the same guard as in the YoY measure: with several years selected the shifted dates would overlap the selection and show a misleading number, so it stays blank. Also blank for the first year because there is no earlier data.
- **Format:** `£#,0`. **Display folder:** 3 Change over time

### 6. Median Price YoY %

```dax
Median Price YoY % =
    IF (
        HASONEVALUE ( dim_date[year] ),
        DIVIDE ( [Median Price] - [Median Price PY], [Median Price PY] )
    )
```

- **In plain English:** Percentage change of the median price compared with the same period last year. Shows only when one year is in context (a year slicer, or a month on a chart axis).
- **Why it exists:** Answers 'is it going up?'. HASONEVALUE is a guard: with all three years selected, 'same period last year' is not a meaningful comparison, so the measure stays blank instead of showing a wrong number. DIVIDE also returns blank, not an error, for the first year.
- **Format:** `0.0%;-0.0%;0.0%`. **Display folder:** 3 Change over time

### 7. Sales Count YoY %

```dax
Sales Count YoY % =
    VAR SalesPY =
        CALCULATE ( [Sales Count], SAMEPERIODLASTYEAR ( dim_date[date] ) )
    RETURN
        IF ( HASONEVALUE ( dim_date[year] ), DIVIDE ( [Sales Count] - SalesPY, SalesPY ) )
```

- **In plain English:** Percentage change in the number of sales compared with the same period last year. Same one-year guard as Median Price YoY %.
- **Why it exists:** Prices and volumes can tell different stories. In this data volumes fell sharply in 2023 while prices held. A variable (VAR) holds the last-year count so it is calculated once.
- **Format:** `0.0%;-0.0%;0.0%`. **Display folder:** 3 Change over time

### 8. Price Growth Full Period %

```dax
Price Growth Full Period % =
    VAR FirstYear =
        CALCULATE ( MIN ( dim_date[year] ), REMOVEFILTERS ( dim_date ) )
    VAR LastYear =
        CALCULATE ( MAX ( dim_date[year] ), REMOVEFILTERS ( dim_date ) )
    VAR PriceFirst =
        CALCULATE ( [Median Price], REMOVEFILTERS ( dim_date ), dim_date[year] = FirstYear )
    VAR PriceLast =
        CALCULATE ( [Median Price], REMOVEFILTERS ( dim_date ), dim_date[year] = LastYear )
    RETURN
        DIVIDE ( PriceLast - PriceFirst, PriceFirst )
```

- **In plain English:** Change in the median price from the first year in the data to the last year, for whatever district or property type is selected.
- **Why it exists:** This is the measure behind the business question (where are prices rising fastest). REMOVEFILTERS on dates makes it ignore the year slicer, so every district is compared over the same full period.
- **Format:** `0.0%;-0.0%;0.0%`. **Display folder:** 3 Change over time

### 9. Price Growth Fixed Mix %

```dax
Price Growth Fixed Mix % =
    VAR FirstYear =
        CALCULATE ( MIN ( dim_date[year] ), REMOVEFILTERS ( dim_date ) )
    VAR LastYear =
        CALCULATE ( MAX ( dim_date[year] ), REMOVEFILTERS ( dim_date ) )
    VAR MedianFirst =
        CALCULATE ( [Median Price], REMOVEFILTERS ( dim_date ), dim_date[year] = FirstYear )
    VAR TypeCounts =
        ADDCOLUMNS (
            VALUES ( dim_property_type[property_type_key] ),
            "@First", CALCULATE ( COUNTROWS ( fact_sales ), REMOVEFILTERS ( dim_date ), dim_date[year] = FirstYear ),
            "@Last", CALCULATE ( COUNTROWS ( fact_sales ), REMOVEFILTERS ( dim_date ), dim_date[year] = LastYear )
        )
    VAR TypesInBoth =
        FILTER ( TypeCounts, [@First] > 0 && [@Last] > 0 )
    VAR TotalFirst = SUMX ( TypesInBoth, [@First] )
    VAR TotalLast = SUMX ( TypesInBoth, [@Last] )
    VAR Weighted =
        CALCULATETABLE (
            ADDCOLUMNS (
                SUMMARIZE ( fact_sales, dim_property_type[property_type_key], fact_sales[price] ),
                "@Weight",
                    VAR TypeKey = dim_property_type[property_type_key]
                    VAR TypeFirst = SUMX ( FILTER ( TypesInBoth, dim_property_type[property_type_key] = TypeKey ), [@First] )
                    VAR TypeLast = SUMX ( FILTER ( TypesInBoth, dim_property_type[property_type_key] = TypeKey ), [@Last] )
                    RETURN
                        IF (
                            TypeLast > 0,
                            CALCULATE ( COUNTROWS ( fact_sales ) ) * DIVIDE ( TypeFirst / TotalFirst, TypeLast / TotalLast ),
                            0
                        )
            ),
            REMOVEFILTERS ( dim_date ),
            dim_date[year] = LastYear
        )
    VAR Cumulative =
        ADDCOLUMNS (
            Weighted,
            "@Cum",
                VAR P = fact_sales[price]
                RETURN SUMX ( FILTER ( Weighted, fact_sales[price] <= P ), [@Weight] )
        )
    VAR TotalWeight = SUMX ( Weighted, [@Weight] )
    VAR Slack = TotalWeight * 0.000000001
    VAR LowerMedian =
        MINX ( FILTER ( Cumulative, [@Cum] >= TotalWeight / 2 - Slack ), fact_sales[price] )
    VAR UpperMedian =
        MINX ( FILTER ( Cumulative, [@Cum] > TotalWeight / 2 + Slack ), fact_sales[price] )
    RETURN
        IF ( TotalWeight > 0, DIVIDE ( ( LowerMedian + UpperMedian ) / 2, MedianFirst ) - 1 )
```

- **In plain English:** Change in the median price from the first year to the last year if the mix of property types had stayed the same as in the first year. It reweights the last year's sales so each type has the share it had in the first year, then takes the median of those reweighted prices and compares it with the first year's median.
- **Why it exists:** This is the answer to the business question. The plain growth measure can rise just because a district sold more detached homes and fewer flats. Both numbers here are medians, so this one can be set next to Price Growth Full Period % and compared. It uses a weighted median: sort the last year's sales by price, give each sale the weight (type share in the first year) divided by (type share in the last year), and take the price where the running weight reaches half. The two middle prices are averaged, as MEDIAN does, so with equal weights it equals MEDIAN. It is heavy for DAX (it loops over every distinct price), so I use it only in the district bar chart and table. The SQL version in sql/10_findings.sql gives the numbers to expect (checks/EXPECTED_NUMBERS.md). Not yet run in Power BI Desktop.
- **Format:** `0.0%;-0.0%;0.0%`. **Display folder:** 3 Change over time

### 10. Share of Sales %

```dax
Share of Sales % =
    DIVIDE ( [Sales Count], CALCULATE ( [Sales Count], ALLSELECTED ( dim_property_type ) ) )
```

- **In plain English:** Each property type's share of all the sales currently selected.
- **Why it exists:** Shows the mix of the market. ALLSELECTED keeps the slicers the user chose but removes the filter from the visual's own rows, so the shares add up to 100% across the rows of a visual. Because it keeps the user's slicers, it shows 100% for a type that is the only one selected in a Property type slicer: that is correct, not a bug.
- **Format:** `0.0%;-0.0%;0.0%`. **Display folder:** 4 Comparison

### 11. Median Price vs Region %

```dax
Median Price vs Region % =
    DIVIDE ( [Median Price], CALCULATE ( [Median Price], REMOVEFILTERS ( dim_location ) ) ) - 1
```

- **In plain English:** How far a district's median price sits above (positive) or below (negative) the median for the whole region, in the same period and property type.
- **Why it exists:** Gives a district a yardstick. REMOVEFILTERS on dim_location lets one visual row show both its own value and the region value.
- **Format:** `0.0%;-0.0%;0.0%`. **Display folder:** 4 Comparison

<!-- MEASURES:END -->

## Data quality

Automated checks run on the exported CSVs after every build: key uniqueness, referential integrity (no orphan fact rows), no orphan dimension rows, completeness, validity, and totals that reconcile to the raw file. A self-test then breaks a copy of the model on purpose, several different ways, and confirms the checks turn red. Two more groups: W01 recomputes the fixed-mix median independently, and O01 and O02 compare every district's median and sale count with the ONS published figures (`checks/ons_reconciliation.md`). Report: `checks/quality_report.md`.

## What the model leaves out (on purpose)

- Address, postcode and house number.
- Inflation adjustment, home size, bedrooms, condition (not in the Land Registry data).
- Wales and other English regions (the pipeline can be pointed at another English region by changing `REGION` in `config.py`).
