# Expected numbers for the dashboard

Use this to check the Power BI measures. Set the slicers as shown and read the measure in a card or table. Every value below was computed by SQL on `model/*.csv`, not by Power BI, so a match means the DAX does what the SQL does. Tests 5 and 6 (fixed mix) are the ones most likely to need debugging: the DAX for it is the longest measure.

| Test | Set up | Measure | Expected value |
|---|---|---|---|
| 1 | No slicers, no filters | Sales Count | 303,284 |
| 1 | No slicers, no filters | Total Sales Value | £76,277,327,652 |
| 1 | No slicers, no filters | Average Price | £251,505 |
| 1 | No slicers, no filters | Median Price | £211,500 |
| 1 | No slicers, no filters | Price Growth Full Period % | +5.3% |
| 2 | Year slicer = 2023 | Median Price | £210,000 |
| 2 | Year slicer = 2023 | Median Price PY | £208,995 |
| 2 | Year slicer = 2023 | Median Price YoY % | +0.5% |
| 2 | Year slicer = 2023 | Sales Count YoY % | -20.1% |
| 2 | Year slicer = 2024 | Median Price | £220,000 |
| 2 | Year slicer = 2024 | Median Price PY | £210,000 |
| 2 | Year slicer = 2024 | Median Price YoY % | +4.8% |
| 2 | Year slicer = 2024 | Sales Count YoY % | +6.6% |
| 3 | No year selected (all three years) | Median Price YoY % | (blank: the one-year guard) |
| 3 | No year selected (all three years) | Sales Count YoY % | (blank: the one-year guard) |
| 3 | No year selected (all three years) | Median Price PY | (blank: the one-year guard) |
| 3 | Year slicer = 2022 | Median Price YoY % | (blank: there is no earlier year) |
| 3 | Year slicer = 2022 | Median Price PY | (blank) |
| 4 | Year slicer = 2024 | Price Growth Full Period % | +5.3%  (same as test 1: this measure ignores the year slicer) |
| 5 | District = Preston (in a table row or by filtering), no other filter | Median Price | £195,000 |
| 5 | District = Preston | Price Growth Full Period % | +16.0% |
| 5 | District = Preston | Median Price vs Region % | -7.8% |
| 5 | District = Preston | Price Growth Fixed Mix % | +7.7%  (first-year median £181,000, reweighted last-year median £195,000) |
| 6 | No filters (the whole region) | Price Growth Fixed Mix % | +3.6%  (reweighted last-year median £216,595) |
| 6 | Year slicer = 2024, District = Preston | Price Growth Fixed Mix % | +7.7%  (same as test 5: this measure ignores the year slicer) |
| 7 | Table with Property type on the rows, no Property type slicer, Year slicer = 2024: row Detached | Sales Count | 21,797 |
| 7 | Table with Property type on the rows, no Property type slicer, Year slicer = 2024: row Detached | Median Price | £360,000 |
| 7 | Table with Property type on the rows, no Property type slicer, Year slicer = 2024: row Detached | Share of Sales % | 22.4% |
| 7 | Table with Property type on the rows, no Property type slicer, Year slicer = 2024: row Semi-detached | Sales Count | 34,792 |
| 7 | Table with Property type on the rows, no Property type slicer, Year slicer = 2024: row Semi-detached | Median Price | £226,000 |
| 7 | Table with Property type on the rows, no Property type slicer, Year slicer = 2024: row Semi-detached | Share of Sales % | 35.7% |
| 7 | Table with Property type on the rows, no Property type slicer, Year slicer = 2024: row Terraced | Sales Count | 29,351 |
| 7 | Table with Property type on the rows, no Property type slicer, Year slicer = 2024: row Terraced | Median Price | £157,000 |
| 7 | Table with Property type on the rows, no Property type slicer, Year slicer = 2024: row Terraced | Share of Sales % | 30.1% |
| 7 | Table with Property type on the rows, no Property type slicer, Year slicer = 2024: row Flat/maisonette | Sales Count | 11,556 |
| 7 | Table with Property type on the rows, no Property type slicer, Year slicer = 2024: row Flat/maisonette | Median Price | £150,000 |
| 7 | Table with Property type on the rows, no Property type slicer, Year slicer = 2024: row Flat/maisonette | Share of Sales % | 11.9% |
| 8 | Property type slicer = Terraced, Year slicer = 2024 | Share of Sales % | 100.0%  (correct: ALLSELECTED keeps the slicer, so the only selected type is the whole) |
