# Data sources

All data is public and free to use under the Open Government Licence v3.0. Downloaded on **10 December 2026**.

## 1. HM Land Registry, Price Paid Data (the sales)

| | |
|---|---|
| What | Every residential property sale registered in England and Wales: price, date, property type, new build or not, freehold or leasehold, district. |
| Publisher | HM Land Registry |
| Page | https://www.gov.uk/government/statistical-data-sets/price-paid-data-downloads |
| Guide to the columns | https://www.gov.uk/guidance/about-the-price-paid-data |
| Files used (yearly, whole of England and Wales, no header row) | `http://prod1.publicdata.landregistry.gov.uk.s3-website-eu-west-1.amazonaws.com/pp-2022.csv`<br>`.../pp-2023.csv`<br>`.../pp-2024.csv` |
| Licence | Open Government Licence v3.0: https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/ |
| Required wording | Contains HM Land Registry data © Crown copyright and database right 2026. This data is licensed under the Open Government Licence v3.0. |

**What I kept in `data/raw/ppd_north_west_2022_2024.csv`** (written by `scripts/fetch_raw.py`):

- Rows: every sale in the 41 Land Registry district names that belong to the North West (35 ONS districts plus 6 old Cumbria names, see below). 380,162 rows out of 2,872,634 in the three national files.
- Columns kept: transaction id, price, date, property type, old/new, duration, town, district, county, category, record status. A header row was added (the original file has none).
- **Columns dropped on purpose: postcode and the address lines (house number, flat, street, locality).** I do not need them to answer the question. Less personal-looking data is safer to publish. The Price Paid page also says the address data contains Ordnance Survey and Royal Mail data with its own terms (personal and non-commercial use), so leaving it out removes that question.
- No values were changed. The row order is by date, then id.
- The exact byte size and SHA-256 of each downloaded file, and the row counts, are in `data/raw/MANIFEST.json`.

## 2. ONS, Local Authority District to Region (April 2025) Lookup in England (V2)

| | |
|---|---|
| What | A 296-row table: each English local authority district code and name, with its region code and name. |
| Publisher | Office for National Statistics, Open Geography Portal |
| Item | https://www.arcgis.com/home/item.html?id=1c17a07ff8fc44218883049f0afa3de1 |
| Data service used | `https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/LAD25_RGN25_EN_LU_v2/FeatureServer/0` |
| Licence | Open Government Licence v3.0 (ONS terms: https://www.ons.gov.uk/methodology/geography/licences) |
| Required wording | Source: Office for National Statistics licensed under the Open Government Licence v.3.0 |

Saved as `data/raw/ons_lad_to_region_apr2025.csv` with the four columns the service returns (LAD25CD, LAD25NM, RGN25CD, RGN25NM).

## 3. ONS, House Price Statistics for Small Areas (the check on my numbers)

I use this to check my district medians and sale counts (`checks/ons_reconciliation.md`). It is not used to build the model.

| | |
|---|---|
| What | Median price paid and number of sales for every local authority, by calendar year ("year ending December"), built by ONS from the same Land Registry data. |
| Latest edition, used for the main check | Median house prices for administrative geographies (formerly HPSSA dataset 9) and Residential property sales for administrative geographies (formerly HPSSA dataset 6), year ending March 2026 edition, published 17 September 2026. Table 2a, columns "Year ending Dec 2022" and "Year ending Dec 2024". Current local authority geography, so the same 35 North West districts as my model. |
| Pages | https://www.ons.gov.uk/peoplepopulationandcommunity/housing/datasets/medianhousepricesforadministrativegeographies<br>https://www.ons.gov.uk/peoplepopulationandcommunity/housing/datasets/residentialpropertysalesforadministrativegeographies |
| Older edition, used only to explain an old disagreement | HPSSA datasets 6, 7, 8 and 9, published 20 September 2023, years up to the year ending March 2023, old geography (six Cumbria districts). Dataset 9 page: https://www.ons.gov.uk/peoplepopulationandcommunity/housing/datasets/medianhousepricefornationalandsubnationalgeographiesquarterlyrollingyearhpssadataset09 |
| Method note | ONS quality and methodology information: https://www.ons.gov.uk/peoplepopulationandcommunity/housing/qmis/housepricestatisticsforsmallareasqmi . It says the statistics cover residential sales at full market value, report medians, join the Price Paid Data to postcodes with the National Statistics Postcode Lookup (records that do not match are left out, which it calls infrequent), and exclude sales such as right to buy and sales subject to a lease or mortgage. |
| Licence | Open Government Licence v3.0. Source: Office for National Statistics licensed under the Open Government Licence v.3.0 |

Saved as two small CSV files in `data/reference/` (`ons_hpssa_current.csv`, `ons_hpssa_sep2023.csv`) by `tools/extract_ons_hpssa.py`, which needs `openpyxl` and `xlrd` and so is not part of `run_all.py`. SHA-256 of the files I downloaded on 10 December 2026:

| File | SHA-256 |
|---|---|
| Median, year ending March 2026 edition (xlsx) | c12935a0848a22141d9ff9b6b2699db05abac719c436c1216cbd974335663489 |
| Sales, year ending March 2026 edition (xlsx) | 57f0e2397734dad8547e635abdde1ab0f9e927b32d6a59d7a81331bf18eb3312 |
| HPSSA dataset 6, 2023 (xls) | 5ea4f356170fa5a1909759c5d527faea5183497af72e726503144db291216fa0 |
| HPSSA dataset 7, 2023 (xls) | ca48cf4c951c30c5d123b564311cc6550cc48e2d08a670777410b4c5c6d5ad95 |
| HPSSA dataset 8, 2023 (xls) | 4868ce36c96d57c9b3ce59ace06f242c625755f0f2a9999090056ea1d6a0e0e0 |
| HPSSA dataset 9, 2023 (xls) | 5124fbe971e0b4c4f41b16aaf8ff46dfe1b0ca05602bf3522cfcff5f81157a26 |

What the two other house price measures are, so I do not mix them up: the **UK House Price Index** (HM Land Registry and ONS) is a price *index*, built from a hedonic regression and an average that is a geometric mean (gov.uk, "About the UK House Price Index", section 4.2, and "Quality and methodology", section 3.2); it is not a median of sale prices. The **HPSSA** above publishes medians.

## 4. My own reference file (not downloaded)

`data/reference/district_aliases.csv` maps 6 old Cumbria district names to the district that replaced them. On **1 April 2023** Cumbria's six districts were merged into two new ones: Cumberland (Allerdale, Carlisle, Copeland) and Westmorland and Furness (Barrow-in-Furness, Eden, South Lakeland). Land Registry rows from early 2022 to early 2023 still use the old names. Without this file those sales would not match the ONS list and would silently drop out. Source of the change: the Cumbria (Structural Changes) Order 2022.

## Known limits of the data

- Land Registry records price paid at registration, and a sale is added to the file after it is registered, so the file for a year keeps growing after the year ends. I downloaded it in December 2026. I cannot measure how long registration takes, because the file has no registration date. This is my best explanation for why an older ONS edition (2023) held fewer 2022 sales than my file (`checks/ons_reconciliation.md`).
- Category B records (repossessions, buy-to-let portfolio and other non-market transfers) are excluded in the model. The counts are in `checks/build_summary.json` and `checks/quality_report.md`.
- Prices are not adjusted for inflation or for the size of the home.
