"""Step 3. Data-quality checks on the EXPORTED model CSVs (the files Power BI reads).

Every check is a SQL query that counts problems. 0 problems = PASS.
Then a self-test breaks a copy of the model on purpose, one fault at a time, and confirms the matching
check turns red. A check that cannot fail proves nothing.
Writes checks/quality_report.md and checks/quality_report.csv. Exits 1 if anything fails.
"""
import csv, json, statistics, sys, tempfile
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import duckdb
import config as C
import build_model
import findings
import reconcile_ons as ONS

TABLES = ["dim_date", "dim_location", "dim_property_type", "dim_tenure", "dim_new_build", "fact_sales"]
MIN_PRICE = 10000
FKS = [("date_key", "dim_date"), ("location_key", "dim_location"), ("property_type_key", "dim_property_type"),
       ("tenure_key", "dim_tenure"), ("new_build_key", "dim_new_build")]


def load_extras(con):
    """Raw file views and the ONS reference tables the checks compare against."""
    con.execute(f"create or replace view raw_ppd as select * from read_csv('{C.PPD_SUBSET.as_posix()}', header=true, "
                "types={'price':'BIGINT','date_of_transfer':'DATE'})")
    con.execute(f"create or replace view raw_ons as select * from read_csv('{C.ONS_FILE.as_posix()}', header=true)")
    con.execute(f"create or replace table ons_current as select * from read_csv('{C.ONS_HPSSA_CURRENT.as_posix()}', header=true)")
    con.execute(f"create or replace table ons_sep2023 as select * from read_csv('{C.ONS_HPSSA_SEP2023.as_posix()}', header=true)")


def load(con):
    for t in TABLES:
        con.execute(f"create or replace table {t} as select * from read_csv('{(C.MODEL / (t + '.csv')).as_posix()}')")
    load_extras(con)
    summary = json.loads((C.CHECKS / "build_summary.json").read_text(encoding="utf-8"))
    con.execute("create or replace table build_summary(step varchar, rows bigint)")
    con.executemany("insert into build_summary values (?, ?)", list(summary.items()))


def independent_weighted_median(con, query=None):
    """Check W01. Recompute the fixed-mix median (sql/10_findings.sql, district_growth_fixed_mix) in plain Python with
    exact fractions, from the model tables, and compare it with the SQL answer. Also proves that equal weights give
    the ordinary median. Returns the number of problems."""
    y0, y1 = con.execute("select min(year), max(year) from dim_date").fetchone()
    sql_rows = con.execute(query or findings.named_queries()["district_growth_fixed_mix"]).fetchall()
    sql = {(r[0], r[1]): r[3] for r in sql_rows}
    data = con.execute(f"""select l.district_name, f.property_type_key, d.year, f.price
                           from fact_sales f join dim_date d using (date_key) join dim_location l using (location_key)
                           where d.year in ({y0}, {y1}) order by f.price""").fetchall()
    groups = {("district", n): [] for n in {r[0] for r in data}}
    groups[("region", f"{C.REGION} (all districts)")] = []
    for n, t, y, p in data:
        groups[("district", n)].append((t, y, p))
        groups[("region", f"{C.REGION} (all districts)")].append((t, y, p))

    def wmedian(pairs):                      # pairs of (price, weight); weights are exact fractions
        pairs = sorted(pairs)
        total = sum(w for _, w in pairs)
        cum, lower, upper = Fraction(0), None, None
        i = 0
        while i < len(pairs):
            j = i
            while j < len(pairs) and pairs[j][0] == pairs[i][0]:   # all sales at this price together
                cum += pairs[j][1]; j += 1
            if lower is None and cum * 2 >= total:
                lower = pairs[i][0]
            if upper is None and cum * 2 > total:
                upper = pairs[i][0]
            i = j
        return Fraction(lower + upper, 2)

    problems = 0
    for key, rows in groups.items():
        n0, n1 = {}, {}
        for t, y, p in rows:
            (n0 if y == y0 else n1)[t] = (n0 if y == y0 else n1).get(t, 0) + 1
        both = [t for t in n0 if t in n1]
        N0, N1 = sum(n0[t] for t in both), sum(n1[t] for t in both)
        w = {t: Fraction(n0[t], N0) / Fraction(n1[t], N1) for t in both}
        mine = wmedian([(p, w[t]) for t, y, p in rows if y == y1 and t in w])
        if abs(float(mine) - sql[key]) > 0.5:
            problems += 1
        last = [p for t, y, p in rows if y == y1]
        if wmedian([(p, Fraction(1)) for p in last]) != Fraction(statistics.median(last)):   # equal weights = plain median
            problems += 1
    return problems + abs(len(groups) - len(sql))


def ons_median_tolerance(con):
    rows = ONS.current_rows(con)
    return sum(abs(r["median_gap_pct"]) > ONS.MEDIAN_TOLERANCE_PCT for r in rows) + abs(len(rows) - 2 * 35)


def ons_count_tolerance(con):
    rows = ONS.current_rows(con)
    return sum(abs(r["sales_gap_pct"]) > ONS.COUNT_TOLERANCE_PCT for r in rows) + abs(len(rows) - 2 * 35)


def build_checks():
    """(id, group, description, sql or function that returns the number of problems)."""
    c = []
    c.append(("K01", "Keys", "fact_sales: transaction_id is unique (the primary key)",
              "select count(*) - count(distinct transaction_id) from fact_sales"))
    for t, k in [("dim_date", "date_key"), ("dim_location", "location_key"), ("dim_property_type", "property_type_key"),
                 ("dim_tenure", "tenure_key"), ("dim_new_build", "new_build_key")]:
        c.append((f"K-{t}", "Keys", f"{t}: {k} is unique and never null",
                  f"select (count(*) - count(distinct {k})) + count(*) filter (where {k} is null) from {t}"))
    c.append(("K02", "Keys", "dim_location: lad_code (the ONS code) is unique",
              "select count(*) - count(distinct lad_code) from dim_location"))
    c.append(("K03", "Keys", "dim_date: the date column is unique",
              "select count(*) - count(distinct date) from dim_date"))
    for fk, dim in FKS:
        c.append((f"R-{fk}", "Referential integrity", f"every fact_sales.{fk} exists in {dim} (no orphan fact rows)",
                  f"select count(*) from fact_sales f left join {dim} d on d.{fk} = f.{fk} where d.{fk} is null"))
    c.append(("N01", "Completeness", "fact_sales has no null in any column",
              "select count(*) from fact_sales where transaction_id is null or date_key is null or location_key is null "
              "or property_type_key is null or tenure_key is null or new_build_key is null or price is null"))
    c.append(("V01", "Validity", f"every price is at least {MIN_PRICE} (the rule applied in the build)",
              f"select count(*) from fact_sales where price < {MIN_PRICE}"))
    c.append(("V02", "Validity", "no price above 20,000,000 (sanity ceiling)",
              "select count(*) from fact_sales where price > 20000000"))
    c.append(("D01", "Date dimension", "dim_date has one row for every calendar day from 1 Jan of the first year to 31 Dec of the last",
              "select abs(count(*) - (datediff('day', min(date), max(date)) + 1)) "
              "+ (case when min(date) = make_date(min(year), 1, 1) and max(date) = make_date(max(year), 12, 31) then 0 else 1 end) from dim_date"))
    c.append(("D02", "Date dimension", "date_key equals the date written as yyyymmdd in every dim_date row",
              "select count(*) from dim_date where date_key <> cast(strftime(date, '%Y%m%d') as integer)"))
    for t, k in [("dim_location", "location_key"), ("dim_property_type", "property_type_key"),
                 ("dim_tenure", "tenure_key"), ("dim_new_build", "new_build_key")]:
        c.append((f"U-{t}", "No orphan dimension rows", f"every {t} row is used by at least one sale",
                  f"select count(*) from {t} d where not exists (select 1 from fact_sales f where f.{k} = d.{k})"))
    c.append(("G01", "Geography", "dim_location holds every ONS district of the region, and only those",
              "select abs((select count(*) from dim_location) - (select count(*) from raw_ons where RGN25NM = (select min(region_name) from dim_location))) "
              "+ (select count(distinct region_name) from dim_location) - 1"))
    c.append(("G02", "Geography", "no sale was dropped because its district is missing from the region map (build_summary step 5 = 0)",
              "select coalesce(sum(rows), 0) from build_summary where step like '5 %'"))
    c.append(("T01", "Totals reconcile", "raw rows = rows now in fact_sales + every row the build dropped (build_summary)",
              "select abs((select rows from build_summary where step like '1 %') - "
              "((select count(*) from fact_sales) + (select sum(rows) from build_summary where step between '2' and '5z')))"))
    c.append(("T02", "Totals reconcile", "fact row count = rows counted straight from the raw file with the same rules (independent query)",
              f"select abs((select count(*) from fact_sales) - (select count(*) from raw_ppd where ppd_category_type='A' and price >= {MIN_PRICE} and record_status='A'))"))
    c.append(("T03", "Totals reconcile", "sum of price in the fact table = sum of price in the raw file with the same rules",
              f"select abs((select sum(price) from fact_sales) - (select sum(price) from raw_ppd where ppd_category_type='A' and price >= {MIN_PRICE} and record_status='A'))"))
    c.append(("T04", "Totals reconcile", "sales count per year is the same in the fact table and the raw file (years that differ)",
              f"""select count(*) from (
                    select year(date_of_transfer) y, count(*) n from raw_ppd where ppd_category_type='A' and price >= {MIN_PRICE} and record_status='A' group by 1) r
                  full join (select d.year y, count(*) n from fact_sales f join dim_date d using (date_key) group by 1) m on m.y = r.y
                  where r.n is distinct from m.n"""))
    c.append(("T05", "Totals reconcile", "sales count per property type is the same in the fact table and the raw file (types that differ)",
              f"""select count(*) from (
                    select property_type code, count(*) n from raw_ppd where ppd_category_type='A' and price >= {MIN_PRICE} and record_status='A' group by 1) r
                  full join (select p.property_type_code code, count(*) n from fact_sales f join dim_property_type p using (property_type_key) group by 1) m on m.code = r.code
                  where r.n is distinct from m.n"""))
    c.append(("W01", "Method", "the fixed-mix median in the findings SQL equals an independent exact-fraction recomputation in Python, for every district and the region (and equal weights give the plain median)",
              independent_weighted_median))
    c.append(("O01", "ONS reconciliation", f"my median price per district and year (2022, 2024) is within {ONS.MEDIAN_TOLERANCE_PCT:g}% of the ONS median, 35 districts (problems = district-years outside)",
              ons_median_tolerance))
    c.append(("O02", "ONS reconciliation", f"my number of sales per district and year is within {ONS.COUNT_TOLERANCE_PCT:g}% of the ONS number of sales (problems = district-years outside)",
              ons_count_tolerance))
    c.append(("S01", "Source quality", "the raw file has no duplicate transaction ids",
              "select count(*) - count(distinct transaction_id) from raw_ppd"))
    return c


def run_checks(con, checks):
    results = []
    for cid, group, desc, sql in checks:
        try:
            problems = sql(con) if callable(sql) else con.execute(sql).fetchone()[0]
            problems = 0 if problems is None else problems
        except Exception as e:  # a check that errors counts as a failure
            problems, desc = -1, f"{desc} (ERROR: {e})"
        results.append({"id": cid, "group": group, "description": desc, "problems": problems,
                        "status": "PASS" if problems == 0 else "FAIL"})
    return results


# Each fault: (name, SQL that breaks the model copy, check ids that must turn red).
FAULTS = [
    ("duplicate a fact row", "insert into fact_sales select * from fact_sales limit 1", {"K01", "T01", "T02", "T03", "T04"}),
    ("point a sale at a location that does not exist", "update fact_sales set location_key = 999 where transaction_id = (select min(transaction_id) from fact_sales)", {"R-location_key"}),
    ("delete a date from dim_date", "delete from dim_date where date = (select min(date) + 100 from dim_date)", {"D01", "R-date_key"}),
    ("set one price to 5 pounds", "update fact_sales set price = 5 where transaction_id = (select min(transaction_id) from fact_sales)", {"V01", "T03"}),
    ("delete one sale", "delete from fact_sales where transaction_id = (select min(transaction_id) from fact_sales)", {"T01", "T02", "T03", "T04"}),
    ("blank a date key", "update fact_sales set date_key = null where transaction_id = (select min(transaction_id) from fact_sales)", {"N01", "R-date_key"}),
    ("add a district nobody sold in", "insert into dim_location values (99, 'E00000000', 'Nowhere', 'E12000002', 'North West')", {"U-dim_location", "G01"}),
    ("repeat a key in dim_property_type", "update dim_property_type set property_type_key = 1", {"K-dim_property_type"}),
    ("raise every price by 10 percent", "update fact_sales set price = cast(price * 1.1 as bigint)", {"O01", "T03"}),
    ("delete 1,000 of Preston's sales", "delete from fact_sales where transaction_id in (select transaction_id from fact_sales f join dim_location l using (location_key) where l.district_name = 'Preston' order by transaction_id limit 1000)", {"O02", "T01", "T02", "T03"}),
    ("make build_summary say 7 sales were dropped for a missing district", "update build_summary set rows = 7 where step like '5 %'", {"G02", "T01"}),
    ("change one price (count stays right)", "update fact_sales set price = price + 1000 where transaction_id = (select min(transaction_id) from fact_sales)", {"T03"}),
]


def selftest(checks):
    out = []
    for name, break_sql, must_fail in FAULTS:
        con = duckdb.connect()
        load(con)
        con.execute(break_sql)
        # W01 is slow and has its own known-bad test below, so the data faults skip it
        res = {r["id"]: r for r in run_checks(con, [c for c in checks if c[0] != "W01"])}
        caught = {i for i in must_fail if res[i]["status"] == "FAIL"}
        out.append({"fault": name, "expected_red": sorted(must_fail), "went_red": sorted(i for i, r in res.items() if r["status"] == "FAIL"),
                    "ok": caught == must_fail})
    # W01 on a known-bad method: the same SQL with the running weight added up from the dearest sale downwards.
    con = duckdb.connect()
    load(con)
    good = findings.named_queries()["district_growth_fixed_mix"]
    bad = good.replace("over (partition by area_type, area order by price) /", "over (partition by area_type, area order by price desc) /")
    assert bad != good
    n_bad = independent_weighted_median(con, bad)
    out.append({"fault": "known-bad method: weighted median accumulated from the top price down", "expected_red": ["W01"],
                "went_red": ["W01"] if n_bad > 0 else [], "ok": n_bad > 0 and independent_weighted_median(con) == 0})
    # A real broken build, not a poke at the data: build the model again with an EMPTY district alias file.
    # The old Cumbria district names then match nothing, so those sales vanish at the join.
    with tempfile.TemporaryDirectory() as tmp:
        empty = Path(tmp) / "empty_aliases.csv"
        empty.write_text("ppd_district,ons_lad_name\n", encoding="utf-8")
        con = duckdb.connect()
        build_model.build(con, empty, quiet=True)
        load_extras(con)
        res = {r["id"]: r for r in run_checks(con, checks)}
        dropped = con.execute("select rows from build_summary where step like '5 %'").fetchone()[0]
        must_fail = {"G02", "T02", "T03"}
        out.append({"fault": f"real broken build: empty alias file, so {dropped:,} Cumbria sales are dropped", "expected_red": sorted(must_fail),
                    "went_red": sorted(i for i, r in res.items() if r["status"] == "FAIL"),
                    "ok": must_fail <= {i for i, r in res.items() if r["status"] == "FAIL"} and dropped > 0})
    return out


def write_ons_reconciliation(con):
    """checks/ons_reconciliation.csv + .md: my medians and counts against the ONS HPSSA, with the reason for each gap."""
    rows = ONS.current_rows(con)
    summ, vint = ONS.summary(rows), ONS.vintage(con, MIN_PRICE)
    with open(C.CHECKS / "ons_reconciliation.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["year", "lad_code", "district", "my_median", "ons_median", "median_gap_pct", "my_sales", "ons_sales", "sales_gap_pct", "reason"])
        for r in rows:
            w.writerow([r["year"], r["lad_code"], r["district"], f"{r['my_median']:.0f}", r["ons_median"], f"{r['median_gap_pct']:.2f}",
                        r["my_sales"], r["ons_sales"], f"{r['sales_gap_pct']:.2f}", ONS.reason(r)])
    (C.CHECKS / "ons_summary.json").write_text(json.dumps({
        "median_tolerance_pct": ONS.MEDIAN_TOLERANCE_PCT, "count_tolerance_pct": ONS.COUNT_TOLERANCE_PCT,
        "current": {str(k): v for k, v in summ.items()}, "vintage_sep2023": vint}, indent=2), encoding="utf-8")
    by = {}
    for r in rows:
        by.setdefault(r["district"], {})[r["year"]] = r
    L = ["# Reconciliation with the ONS house price statistics", "",
         "I compare my median price and my number of sales for each of the 35 districts with the Office for National Statistics "
         "(ONS) House Price Statistics for Small Areas, the edition for the year ending March 2026 (published 17 September 2026; "
         "data/SOURCES.md has the link). ONS also builds its figures from the HM Land Registry Price Paid Data, "
         "so a large gap would mean I filtered or joined wrongly. Both sides cover all dwellings, calendar years 2022 and 2024 "
         "(ONS \"year ending December\").", "",
         f"**Tolerance:** my median within {ONS.MEDIAN_TOLERANCE_PCT:g}% of the ONS median, and my count of sales within {ONS.COUNT_TOLERANCE_PCT:g}% of the ONS count, "
         "for every district and both years (checks O01 and O02). I set these after seeing the gaps, so they are a guard against regressions, not an independent test.", "",
         "| Year | Districts | Within median tolerance | Mean absolute median gap | Largest median gap | Within count tolerance | Largest count gap |",
         "|---|---:|---:|---:|---|---:|---:|"]
    for y, v in summ.items():
        L.append(f"| {y} | {v['districts']} | {v['within_tolerance_median']} | {v['mean_abs_median_gap_pct']:.2f}% | "
                 f"{v['max_abs_median_gap_pct']:.2f}% ({v['worst_district']}) | {v['within_tolerance_sales']} | {v['max_abs_sales_gap_pct']:.2f}% |")
    L += ["", "## Every district", "",
          "| District | 2022 mine | 2022 ONS | Gap | 2024 mine | 2024 ONS | Gap | Sales 2022 mine / ONS | Sales 2024 mine / ONS | Reason for any gap |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for name in sorted(by):
        a, b = by[name][2022], by[name][2024]
        why = "; ".join(f"{y}: {ONS.reason(r)}" for y, r in ((2022, a), (2024, b)) if ONS.reason(r) != "identical") or "identical both years"
        L.append(f"| {name} | £{a['my_median']:,.0f} | £{a['ons_median']:,.0f} | {a['median_gap_pct']:+.2f}% | £{b['my_median']:,.0f} | £{b['ons_median']:,.0f} | "
                 f"{b['median_gap_pct']:+.2f}% | {a['my_sales']:,} / {a['ons_sales']:,} | {b['my_sales']:,} / {b['ons_sales']:,} | {why} |")
    L += ["", "## Why the older ONS edition disagreed more", "",
          "The first ONS file I found was the 20 September 2023 edition (HPSSA datasets 6 to 9), which only reaches the year ending March 2023 and still uses "
          f"the six old Cumbria districts. Against it, for 2022, my medians for its {vint['areas']} areas differ by {vint['mean_abs_median_gap_pct']:.1f}% on average, and by "
          f"{vint['worst_gap_pct']:+.1f}% in {vint['worst_area']}. The sale counts show where it comes from: that edition counted "
          f"{vint['ons_sales_new']:,} new-build sales in 2022 where my file, downloaded in December 2026, has {vint['my_sales_new']:,}, "
          f"and {vint['ons_sales_existing']:,} existing-home sales where I have {vint['my_sales_existing']:,}. "
          "My best explanation is the data cut-off: ONS built that edition from the Price Paid file as it stood in 2023, and sales are added to the file after their sale date, "
          "so it held fewer 2022 sales than the file I downloaded in December 2026. I cannot test this, because the file has no registration date. "
          "The newer ONS edition (built in 2026 from a later file) agrees with me closely, which supports it. "
          "ONS also says (quality note, section on output quality) that Price Paid records it cannot match to a postcode are left out; it says these are infrequent.", ""]
    (C.CHECKS / "ons_reconciliation.md").write_text("\n".join(L), encoding="utf-8")


def main():
    con = duckdb.connect()
    load(con)
    checks = build_checks()
    results = run_checks(con, checks)
    st = selftest(checks)

    n_pass = sum(r["status"] == "PASS" for r in results)
    n_fail = len(results) - n_pass
    st_ok = sum(s["ok"] for s in st)
    tables = {t: con.execute(f"select count(*) from {t}").fetchone()[0] for t in TABLES}

    with open(C.CHECKS / "quality_report.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "group", "description", "problems", "status"])
        w.writeheader(); w.writerows(results)
    L = ["# Data-quality report", "",
         f"**Result: {n_pass} of {len(results)} checks passed, {n_fail} failed.** "
         f"Self-test: {st_ok} of {len(st)} deliberate faults were caught.", "",
         "Checks run on the exported CSVs in `model/`, the same files Power BI reads. "
         "A check counts problems; 0 means PASS.", "",
         "## Table sizes", "", "| Table | Rows |", "|---|---:|"]
    L += [f"| {t} | {n:,} |" for t, n in tables.items()]
    L += ["", "## Checks", "", "| ID | Group | What it checks | Problems | Result |", "|---|---|---|---:|---|"]
    L += [f"| {r['id']} | {r['group']} | {r['description']} | {r['problems']} | **{r['status']}** |" for r in results]
    L += ["", "## Self-test: does each check turn red when the data is wrong?", "",
          "A copy of the model is broken on purpose, one fault at a time. The listed checks must fail.", "",
          "| Fault injected | Checks that must fail | Checks that did fail | Caught? |", "|---|---|---|---|"]
    L += [f"| {s['fault']} | {', '.join(s['expected_red'])} | {', '.join(s['went_red'])} | {'YES' if s['ok'] else '**NO**'} |" for s in st]
    summ = json.loads((C.CHECKS / "build_summary.json").read_text(encoding="utf-8"))
    L += ["", "## Where every raw row went", "", "| Step | Rows |", "|---|---:|"] + [f"| {k} | {v:,} |" for k, v in summ.items()]
    (C.CHECKS / "quality_report.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    write_ons_reconciliation(con)

    for r in results:
        print(f"[quality] {r['status']}  {r['id']:<22} {r['description'][:90]}")
    print(f"[quality] self-test: {st_ok}/{len(st)} deliberate faults caught")
    print(f"[quality] RESULT: {n_pass}/{len(results)} checks passed, {n_fail} failed")
    if n_fail or st_ok != len(st):
        sys.exit(1)


if __name__ == "__main__":
    main()
