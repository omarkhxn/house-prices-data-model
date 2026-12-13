# A documented data model and Power BI dashboard: North West house prices, 2022 to 2024

> **In plain words:** A Power BI dashboard of 303,284 North West house sales. My prices match the published ONS figures within 1.02%. Preston looks like the fastest riser, but it is 4th once you compare the same types of home.

**Question:** where are house prices rising fastest in the North West of England, once the mix of homes sold is held fixed?
**Data:** HM Land Registry Price Paid Data and the ONS district to region lookup, checked against the ONS published district medians. All public, under the Open Government Licence. See `data/SOURCES.md`.
**What I built:** a documented star schema, a data-quality test suite that I also tested, eleven DAX measures, a Power BI project, and a one-page report.

> Built with AI assistance (Claude Code); I designed and verified the checks.

<!-- ANSWER:START -->
**Short answer, from `REPORT.md`:** the region's median price rose 5.3% from 2022 to 2024. Preston has the highest headline rise (+16.0%), but at a fixed mix of property types it rises +7.7% and ranks number 4. The fixed-mix leaders are West Lancashire (+9.1%), Rossendale (+8.8%) and Blackburn with Darwen (+8.0%).
<!-- ANSWER:END -->

## The dashboard

![The Power BI report page, refreshed from the model CSVs](docs/dashboard.png)

Opened in Power BI Desktop (version 2.160, Windows) on 13 December 2026 and refreshed from the CSVs in `model/`. Then all 38 values in `checks/EXPECTED_NUMBERS.md` were read from Power BI's own engine with DAX queries: 38 of 38 match. To repeat this check, open the `.pbip` in Power BI Desktop and run `powershell -ExecutionPolicy Bypass -File tools\pbi_check\check_expected.ps1 -Refresh`. It prints PASS or FAIL for each value. Changing one expected value on purpose makes it fail, so it can catch a wrong number.

## Rebuild everything with one command

You need Python 3.9 or newer. The only package is `duckdb`.

**Windows (PowerShell):**

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run_all.py
```

**Mac / Linux:**

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run_all.py
```

It takes about 1 to 4 minutes.

`run_all.py` starts from the raw files in `data/raw/` and rebuilds: the star schema CSVs, the quality report and the ONS reconciliation, the findings, the Power BI project files, `REPORT.md` and the expected-numbers table. If `data/raw/` is empty it downloads the data first (about 500 MB, then cuts it to the North West). `python run_all.py --refresh` downloads again from the official sources. It stops at the first failing step, and the data-quality checks must pass or the build stops.

The Power BI project reads the CSVs through a parameter called `DataFolder`. The files I commit hold a placeholder path. `python run_all.py --set-data-folder` writes this machine's full path to `model/` into the project (that file then belongs to this machine), or set the parameter in Power BI under Home > Transform data > Edit parameters.

## Where to look

| File or folder | What it is |
|---|---|
| `REPORT.md` | One-page answer: question, reader, findings, check against ONS, recommendation, limits. Numbers are filled in by code. |
| `MODEL.md` | The schema diagram, the grain, keys, relationships, design decisions, and all 11 DAX measures with plain-English meaning. |
| `data/SOURCES.md` | Exact URLs, download date, licence, what was kept and dropped. |
| `data/raw/` | The raw files (cut to the North West) and `MANIFEST.json` with checksums. |
| `data/reference/` | `district_aliases.csv` (my one hand-made file: six old Cumbria names to the new ones) and two small ONS files used for the reconciliation. |
| `sql/` | All data logic as SQL (DuckDB): staging, dimensions, fact table, findings. |
| `scripts/` | The Python that runs the SQL, the checks and builds the Power BI files. |
| `model/` | The star schema as six CSV files. Power BI reads these. |
| `checks/quality_report.md` | Pass/fail report for every data-quality check, plus a self-test that breaks the model on purpose. |
| `checks/ons_reconciliation.md` | My median and sale count for every district against ONS, 2022 and 2024, with the reason for each gap. |
| `checks/EXPECTED_NUMBERS.md` | Values the dashboard must show (computed by SQL, not by Power BI). |
| `findings/` | The result tables behind `REPORT.md` as CSV and JSON. |
| `powerbi/` | The Power BI project (PBIP): semantic model in TMDL, one report page in PBIR. |
| `tools/` | Optional tools: the Power BI number check, the TMDL parser check and the ONS file extractor. |
| `docs/` | The dashboard screenshot. |

## What is checked, and how

<!-- CHECKS:START -->
Last run: 33 of 33 data-quality checks pass, and the self-test caught 14 of 14 deliberate faults (`checks/quality_report.md`).
<!-- CHECKS:END -->

| Claim | How it is checked |
|---|---|
| The star schema CSVs are consistent and complete | The data-quality checks run on the exported CSVs. Totals reconcile to the raw file with an independent query. |
| The checks can fail | The self-test in `scripts/quality_checks.py` breaks a copy of the model in several ways, including a real build with an empty alias file, and each break must turn the matching check red. |
| My district medians agree with ONS | Checks O01 and O02, tolerance 2% on the median and 5% on the count, table in `checks/ons_reconciliation.md`. |
| The fixed-mix method is computed correctly | Check W01 recomputes it in Python with exact fractions, and a known-bad variant must fail. |
| The Power BI report files follow Microsoft's format | `python scripts/validate_pbip_schemas.py --selftest` (needs `pip install jsonschema referencing` and internet) validates every JSON file against Microsoft's published schemas and shows three broken copies being rejected. |
| The model files are valid TMDL | `python tools/tmdl_check/selftest.py` (needs the .NET 8 SDK) loads the model with Microsoft's TMDL parser (Microsoft.AnalysisServices 19.84.1) and shows three broken copies being rejected. It does not check that the DAX or Power Query logic is right. |
| The DAX measures return the numbers in `checks/EXPECTED_NUMBERS.md` | `tools/pbi_check/check_expected.ps1` queries the open Power BI Desktop file and compares all 38 values. The expected numbers were computed with SQL, which follows the same definitions. Last run: 38 of 38 pass (13 December 2026). |

## Credits and licence

Code: MIT (see `LICENSE`).

Contains HM Land Registry data © Crown copyright and database right 2026. This data is licensed under the Open Government Licence v3.0.
Source: Office for National Statistics licensed under the Open Government Licence v.3.0.
