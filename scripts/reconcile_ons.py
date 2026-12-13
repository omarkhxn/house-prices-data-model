"""Compare my district medians and sale counts with the ONS House Price Statistics for Small Areas (HPSSA).

Main comparison: the latest ONS edition (year ending March 2026, published 17 Sep 2026), same districts as my model,
for the calendar years 2022 and 2024 (ONS "year ending December"). Same definition on both sides: all dwellings.
Side note: the older ONS edition of 20 Sep 2023 (old Cumbria districts), to show what a data cut-off does to the gap.
Used by quality_checks.py (which also writes checks/ons_reconciliation.*).
"""
import statistics

MEDIAN_TOLERANCE_PCT = 2.0     # every district-year: my median within +/-2% of the ONS median
COUNT_TOLERANCE_PCT = 5.0      # every district-year: my sale count within +/-5% of the ONS count
YEARS = (2022, 2024)


def current_rows(con):
    """One row per district and year: my median and count, ONS median and count, gaps. Needs tables
    fact_sales, dim_date, dim_location and ons_current (data/reference/ons_hpssa_current.csv)."""
    out = []
    for y in YEARS:
        q = f"""
        select l.lad_code, l.district_name, median(f.price) as my_median, count(*) as my_sales,
               o.median_dec{y} as ons_median, o.sales_dec{y} as ons_sales
        from fact_sales f join dim_date d using (date_key) join dim_location l using (location_key)
             join ons_current o on o.lad_code = l.lad_code
        where d.year = {y}
        group by l.lad_code, l.district_name, o.median_dec{y}, o.sales_dec{y} order by l.district_name"""
        for code, name, mm, ms, om, osales in con.execute(q).fetchall():
            out.append({"year": y, "lad_code": code, "district": name, "my_median": mm, "ons_median": om,
                        "median_gap_pct": 100 * (mm / om - 1), "my_sales": ms, "ons_sales": osales,
                        "sales_gap_pct": 100 * (ms / osales - 1)})
    return out


def reason(r):
    """A plain-English reason, built from the numbers in the row (no free text)."""
    m, s = r["median_gap_pct"], r["sales_gap_pct"]
    if abs(m) <= 0.05 and abs(s) <= 0.05:
        return "identical"
    parts = []
    if abs(s) > 0.05:
        n = r["my_sales"] - r["ons_sales"]
        parts.append(f"I count {abs(n)} {'more' if n > 0 else 'fewer'} sales than ONS ({s:+.1f}%)")
    if abs(m) > 0.05:
        parts.append(f"median differs by £{abs(r['my_median'] - r['ons_median']):,.0f}; a median moves when the set of sales differs")
    return "; ".join(parts)


def summary(rows):
    out = {}
    for y in YEARS:
        rs = [r for r in rows if r["year"] == y]
        g = [abs(r["median_gap_pct"]) for r in rs]
        s = [abs(r["sales_gap_pct"]) for r in rs]
        worst = max(rs, key=lambda r: abs(r["median_gap_pct"]))
        out[y] = {"districts": len(rs), "mean_abs_median_gap_pct": statistics.mean(g), "max_abs_median_gap_pct": max(g),
                  "worst_district": worst["district"], "max_abs_sales_gap_pct": max(s),
                  "within_tolerance_median": sum(x <= MEDIAN_TOLERANCE_PCT for x in g),
                  "within_tolerance_sales": sum(x <= COUNT_TOLERANCE_PCT for x in s),
                  "my_sales": sum(r["my_sales"] for r in rs), "ons_sales": sum(r["ons_sales"] for r in rs)}
    return out


def vintage(con, min_price):
    """Old ONS edition (20 Sep 2023, old Cumbria districts) vs my raw file with the same rules, year 2022.
    Needs views raw_ppd and table ons_sep2023. Matches on district name."""
    q = f"""
    with mine as (
        select upper(regexp_replace(district, '[^A-Za-z ]', '', 'g')) as k, count(*) as n,
               median(price) as med,
               count(*) filter (where old_new = 'Y') as n_new, count(*) filter (where old_new = 'N') as n_old
        from raw_ppd where ppd_category_type = 'A' and price >= {min_price} and record_status = 'A'
          and year(date_of_transfer) = 2022 group by 1),
    ons as (select upper(regexp_replace(lad_name, '[^A-Za-z ]', '', 'g')) as k, lad_name, * exclude (lad_name) from ons_sep2023)
    select ons.lad_name, mine.med, ons.median_dec2022, mine.n, ons.sales_all_dec2022, mine.n_new, ons.sales_new_dec2022,
           mine.n_old, ons.sales_existing_dec2022
    from ons join mine using (k) order by ons.lad_name"""
    rows = con.execute(q).fetchall()
    gaps = [(r[0], 100 * (r[1] / r[2] - 1)) for r in rows]
    worst = max(gaps, key=lambda g: abs(g[1]))
    return {"areas": len(rows), "mean_abs_median_gap_pct": statistics.mean(abs(g[1]) for g in gaps),
            "worst_area": worst[0], "worst_gap_pct": worst[1],
            "my_sales_all": sum(r[3] for r in rows), "ons_sales_all": sum(r[4] for r in rows),
            "my_sales_new": sum(r[5] for r in rows), "ons_sales_new": sum(r[6] for r in rows),
            "my_sales_existing": sum(r[7] for r in rows), "ons_sales_existing": sum(r[8] for r in rows)}
