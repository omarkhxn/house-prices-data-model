"""Optional tool (not part of run_all). Turns the ONS house price files into the two small CSVs in data/reference/.

Why this is a separate tool: the ONS files are Excel (the 2023 one is the old .xls format), so reading them needs
two extra packages (openpyxl and xlrd). run_all.py reads only the small CSVs this tool writes, so the main build
needs nothing but duckdb.

Usage:  python tools/extract_ons_hpssa.py <folder with the downloaded files>
Expected file names in that folder (download links are in data/SOURCES.md):
  current_median.xlsx   Median house prices for administrative geographies, year ending March 2026 edition
  current_sales.xlsx    Residential property sales for administrative geographies, year ending March 2026 edition
  sep2023_ds6.xls, sep2023_ds7.xls, sep2023_ds8.xls, sep2023_ds9.xls   HPSSA datasets 6 to 9, release of 20 Sep 2023
Needs:  pip install openpyxl xlrd
"""
import csv, hashlib, sys
from pathlib import Path

REF = Path(__file__).resolve().parent.parent / "data" / "reference"
REGION_NAME = "North West"
COL = {"d2022": "Year ending Dec 2022", "d2024": "Year ending Dec 2024"}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def xlsx_table(path):
    import openpyxl
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True)["2a"]
    rows = list(ws.iter_rows(values_only=True))
    head = list(rows[2])
    return head, [dict(zip(head, r)) for r in rows[3:] if r and r[1] == REGION_NAME]


def xls_table(path):
    import xlrd
    s = xlrd.open_workbook(str(path)).sheet_by_name("2a")
    head = [str(c.value).strip() for c in s.row(6)]
    return head, [dict(zip(head, [c.value for c in s.row(r)])) for r in range(7, s.nrows) if s.row(r)[1].value == REGION_NAME]


def main(folder):
    folder = Path(folder)
    _, med = xlsx_table(folder / "current_median.xlsx")
    _, cnt = xlsx_table(folder / "current_sales.xlsx")
    cnt = {r["Local authority code"]: r for r in cnt}
    with open(REF / "ons_hpssa_current.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["lad_code", "lad_name", "median_dec2022", "median_dec2024", "sales_dec2022", "sales_dec2024"])
        for r in sorted(med, key=lambda r: r["Local authority code"]):
            c = cnt[r["Local authority code"]]
            w.writerow([r["Local authority code"], r["Local authority name"], int(r[COL["d2022"]]), int(r[COL["d2024"]]),
                        int(c[COL["d2022"]]), int(c[COL["d2024"]])])
    tabs = {n: xls_table(folder / f"sep2023_ds{n}.xls")[1] for n in (6, 7, 8, 9)}
    by = {n: {r["Local authority code"].strip(): r for r in rows} for n, rows in tabs.items()}
    col = "Year ending Dec 2022"
    with open(REF / "ons_hpssa_sep2023.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["lad_code", "lad_name", "median_dec2022", "sales_all_dec2022", "sales_new_dec2022", "sales_existing_dec2022"])
        for code in sorted(by[9]):
            w.writerow([code, by[9][code]["Local authority name"].strip(), int(by[9][code][col]), int(by[6][code][col]),
                        int(by[7][code][col]), int(by[8][code][col])])
    for p in sorted(folder.glob("*.xls*")):
        print(f"{p.name}  sha256 {sha(p)}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
