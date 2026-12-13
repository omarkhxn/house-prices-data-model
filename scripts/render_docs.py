"""Step 6. Turn findings into REPORT.md and a table of expected dashboard numbers.
Every number in both files is read from findings/*.csv or computed here from model/*.csv."""
import csv, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import duckdb
import config as C

F = json.loads((C.ROOT / "findings" / "findings.json").read_text(encoding="utf-8"))


def gbp(x):
    return f"£{x:,.0f}"


def pct(x, signed=True):
    return f"{x:+.1f}%" if signed else f"{x:.1f}%"


def connect():
    con = duckdb.connect()
    for t in ["fact_sales", "dim_date", "dim_location", "dim_property_type", "dim_tenure", "dim_new_build"]:
        con.execute(f"create view {t} as select * from read_csv('{(C.MODEL / (t + '.csv')).as_posix()}')")
    return con


def report():
    y0, y1 = F["years"]
    by_year = {r["year"]: r for r in F["region_by_year"]}
    dg = F["district_growth"]
    fm_rows = [r for r in F["district_growth_fixed_mix"] if r["area_type"] == "district"]
    fm_region = next(r for r in F["district_growth_fixed_mix"] if r["area_type"] == "region")
    fm = {r["district_name"]: r["fixed_mix_growth_pct"] for r in fm_rows}
    fm_rank = {r["district_name"]: i + 1 for i, r in enumerate(fm_rows)}
    head_rank = {r["district_name"]: i + 1 for i, r in enumerate(dg)}
    n_districts = len(dg)
    boot = {b["area"]: b for b in F["bootstrap"]}
    boot_fm = {b["area"]: b for b in F["bootstrap_fixed_mix"]}
    top = dg[0]["district_name"]
    top_head, top_fm = dg[0]["growth_pct"], fm[top]
    mix_share = 100 * (top_head - top_fm) / top_head           # share of the headline rise that is a change of mix
    mix_words = "about half" if 40 <= mix_share <= 60 else ("most" if mix_share > 60 else "less than half")
    mix = F["mix_top_district"]
    pick = lambda yr, t: next(r for r in mix if r["year"] == yr and r["property_type_name"].startswith(t))
    det0, det1, flat0, flat1 = pick(y0, "Detached"), pick(y1, "Detached"), pick(y0, "Flat"), pick(y1, "Flat")
    r0, r1 = by_year[y0], by_year[y1]
    vol = 100 * (r1["sales_count"] / r0["sales_count"] - 1)
    nm = C.REGION
    with open(C.CHECKS / "quality_report.csv", newline="", encoding="utf-8") as f:
        qc = list(csv.DictReader(f))
    npass = sum(r["status"] == "PASS" for r in qc)
    tg = F["type_growth"]
    t_line = ", ".join(f"{t['property_type_name'].lower()} {pct(t['growth_pct'])}" for t in tg)
    falls = [d for d in dg if d["growth_pct"] < 0]
    summ = json.loads((C.CHECKS / "build_summary.json").read_text(encoding="utf-8"))
    n_fact = list(summ.values())[-1]
    ons = json.loads((C.CHECKS / "ons_summary.json").read_text(encoding="utf-8"))
    o22, o24, ov = ons["current"]["2022"], ons["current"]["2024"], ons["vintage_sep2023"]
    boot_region = boot[f"{nm} (all districts)"]

    # leaders on the fixed-mix measure, and whether their ranges overlap
    lead = fm_rows[:5]
    lead_txt = "; ".join(f"{r['district_name']} {pct(r['fixed_mix_growth_pct'])} (95% range {pct(boot_fm[r['district_name']]['ci_low_pct'])} to {pct(boot_fm[r['district_name']]['ci_high_pct'])})" for r in lead)
    overlap = all(boot_fm[a["district_name"]]["ci_low_pct"] <= boot_fm[lead[0]["district_name"]]["ci_high_pct"] for a in lead[1:])
    both = [r["district_name"] for r in fm_rows[:10] if head_rank[r["district_name"]] <= 10]

    # new builds in the headline district
    nbt = F["top_district_new_build_by_type"]
    nbm = F["top_district_new_build_median"]
    det_nb = next(r for r in nbt if r["year"] == y0 and r["property_type_name"] == "Detached")
    nb0 = next(r for r in nbm if r["year"] == y0 and r["new_build_name"] == "New build")
    ex0 = next(r for r in nbm if r["year"] == y0 and r["new_build_name"] == "Existing property")
    nb1 = next(r for r in nbm if r["year"] == y1 and r["new_build_name"] == "New build")
    ex1 = next(r for r in nbm if r["year"] == y1 and r["new_build_name"] == "Existing property")
    region_nb = {r["year"]: r for r in F["new_build_by_year"] if r["new_build_name"] == "New build"}
    region_tot = {y: sum(r["sales_count"] for r in F["new_build_by_year"] if r["year"] == y) for y in (y0, y1)}
    region_nb_share0 = 100 * region_nb[y0]["sales_count"] / region_tot[y0]
    ex_growth = 100 * (ex1["median_price"] / ex0["median_price"] - 1)

    L = f"""# Where are house prices rising fastest in the {nm}?

**Question.** Between {y0} and {y1}, which districts of the {nm} saw the biggest rise in typical house prices, once the mix of homes sold is held fixed?

**Who this is for.** I wrote it for the regional manager of an estate agency chain in the {nm} (an imagined reader for this project) who must decide which three districts get an extra valuer next year.

**Data.** HM Land Registry Price Paid Data, {n_fact:,} standard sales in {n_districts} districts, joined to the ONS district to region lookup. Prices are what buyers paid, not asking prices. Details and licence: `data/SOURCES.md`. {npass} of {len(qc)} data-quality checks pass (`checks/quality_report.md`). My medians match the ONS published medians for all {o22['districts']} districts in both years (see the check against ONS below).

## Findings

1. **The region rose {pct(100 * (r1['median_price'] / r0['median_price'] - 1), False)} but the market got quieter.** The median price went from {gbp(r0['median_price'])} in {y0} to {gbp(r1['median_price'])} in {y1}. The number of sales fell from {r0['sales_count']:,} to {r1['sales_count']:,} (down {abs(vol):.1f}%). A 95% range for the price rise is {boot_region['ci_low_pct']}% to {boot_region['ci_high_pct']}%. At the {y0} mix of home types the region rose {pct(fm_region['fixed_mix_growth_pct'], False)}.
2. **The headline leader, {top}, drops from first to number {fm_rank[top]} once the mix is held fixed, and {mix_words} of its rise is a change in what was sold.** Its median went from {gbp(dg[0]['median_first'])} to {gbp(dg[0]['median_last'])} ({pct(top_head)}). Detached homes rose from {det0['share_pct']}% to {det1['share_pct']}% of its sales and flats fell from {flat0['share_pct']}% to {flat1['share_pct']}%. If I reweight the {y1} sales to the {y0} mix of types and compare medians with medians, {top} rises {pct(top_fm)}: {top_head - top_fm:.1f} of the {top_head:.1f} points ({mix_share:.0f}%) came from the mix. The fixed-mix leaders are {lead_txt}. {"The ranges overlap, so I would not separate the five places on this evidence alone." if overlap else ""} {"Only " + falls[0]["district_name"] + " fell on the headline measure (" + pct(falls[0]["growth_pct"]) + ")." if len(falls) == 1 else (str(len(falls)) + " districts fell on the headline measure: " + ", ".join(d["district_name"] + " (" + pct(d["growth_pct"]) + ")" for d in falls) + ".") if falls else "No district fell on the headline measure."}
3. **{top} is a new-build market, but new builds do not explain its rise.** {nb0['share_pct']}% of its {y0} sales were new builds, against {region_nb_share0:.1f}% for the region, and {det_nb['new_build_sales']} of its {det_nb['sales_count']} detached sales in {y0} were new builds (their median £{nb0['median_price']:,.0f} against £{ex0['median_price']:,.0f} for existing homes). The new-build share fell to {nb1['share_pct']}% by {y1}, so it did not push the {y1} median up. Looking at existing homes only, {top} rose {pct(ex_growth)}.
4. **Terraced homes rose most; flats rose least.** Region-wide: {t_line}.

## Check against ONS

The Office for National Statistics publishes median prices and sale counts for each district, built from the same Land Registry file. In the latest edition (year ending March 2026, published 17 September 2026) my median is within {o22['max_abs_median_gap_pct']:.2f}% of ONS for every district in {y0} and within {o24['max_abs_median_gap_pct']:.2f}% in {y1} (mean gap {o22['mean_abs_median_gap_pct']:.2f}% and {o24['mean_abs_median_gap_pct']:.2f}%), and my count of sales is within {max(o22['max_abs_sales_gap_pct'], o24['max_abs_sales_gap_pct']):.1f}%. The tolerance I set is {ons['median_tolerance_pct']:g}% for the median and {ons['count_tolerance_pct']:g}% for the count (I set it after seeing the gaps, so it guards against regressions rather than proving anything), and checks O01 and O02 enforce it. An older ONS edition (September 2023) disagreed more: {ov['mean_abs_median_gap_pct']:.1f}% on average and {ov['worst_gap_pct']:+.1f}% in {ov['worst_area']}, because it counted {ov['ons_sales_new']:,} new-build sales in {y0} where my file has {ov['my_sales_new']:,}. I think the older file simply held fewer of the late-registered sales, but I cannot test that. The 35-district table with a reason for each gap is in `checks/ons_reconciliation.md`.

## Recommendation

For the regional manager: rank districts on the fixed-mix growth, not the headline median, and put the extra valuers where the rise holds up once the mix is fixed. Start with the top three on that measure, {fm_rows[0]['district_name']} ({pct(fm_rows[0]['fixed_mix_growth_pct'])}), {fm_rows[1]['district_name']} ({pct(fm_rows[1]['fixed_mix_growth_pct'])}) and {fm_rows[2]['district_name']} ({pct(fm_rows[2]['fixed_mix_growth_pct'])}), and treat {top} as rising {pct(top_fm)}, not {pct(top_head)}. {len(both)} districts are in the top 10 on both measures ({", ".join(both)}), so they are the safest picks. Because the five leaders are close, check the type of home before acting: the strongest type differs by district.

## Limits

- Three years only, and prices are not adjusted for inflation.
- A median ignores home size, bedrooms and condition. Holding the mix of four property types fixed is a rough control, not a full price index.
- Non-standard sales (category B, such as repossessions) and {summ.get('3 dropped: price under 10000', 0)} sales under £10,000 are left out.
- The 95% ranges come from resampling the sales {F['bootstrap_note'].split()[0]} times. For {top} the {y0} to {y1} rise is {boot[top]['ci_low_pct']}% to {boot[top]['ci_high_pct']}% on the headline measure and {boot_fm[top]['ci_low_pct']}% to {boot_fm[top]['ci_high_pct']}% at fixed mix. They are not forecasts.
"""
    return L


def expected():
    con = connect()
    q = lambda s: con.execute(s).fetchall()
    one = lambda s: con.execute(s).fetchone()[0]
    base = "from fact_sales f join dim_date d using (date_key) join dim_location l using (location_key) join dim_property_type p using (property_type_key)"
    med = lambda where="1=1": one(f"select median(f.price) {base} where {where}")
    cnt = lambda where="1=1": one(f"select count(*) {base} where {where}")
    y0, y1 = F["years"]
    rows = []

    def add(test, setup, measure, value):
        rows.append((test, setup, measure, value))

    add("1", "No slicers, no filters", "Sales Count", f"{cnt():,}")
    add("1", "No slicers, no filters", "Total Sales Value", gbp(one(f'select sum(f.price) {base}')))
    add("1", "No slicers, no filters", "Average Price", gbp(one(f'select avg(f.price) {base}')))
    add("1", "No slicers, no filters", "Median Price", gbp(med()))
    add("1", "No slicers, no filters", "Price Growth Full Period %", pct(100 * (med(f'd.year={y1}') / med(f'd.year={y0}') - 1)))
    for y in (y0 + 1, y1):
        m, mp = med(f"d.year={y}"), med(f"d.year={y-1}")
        add("2", f"Year slicer = {y}", "Median Price", gbp(m))
        add("2", f"Year slicer = {y}", "Median Price PY", gbp(mp))
        add("2", f"Year slicer = {y}", "Median Price YoY %", pct(100 * (m / mp - 1)))
        add("2", f"Year slicer = {y}", "Sales Count YoY %", pct(100 * (cnt(f'd.year={y}') / cnt(f'd.year={y-1}') - 1)))
    add("3", "No year selected (all three years)", "Median Price YoY %", "(blank: the one-year guard)")
    add("3", "No year selected (all three years)", "Sales Count YoY %", "(blank: the one-year guard)")
    add("3", "No year selected (all three years)", "Median Price PY", "(blank: the one-year guard)")
    add("3", f"Year slicer = {y0}", "Median Price YoY %", "(blank: there is no earlier year)")
    add("3", f"Year slicer = {y0}", "Median Price PY", "(blank)")
    add("4", f"Year slicer = {y1}", "Price Growth Full Period %", pct(100 * (med(f'd.year={y1}') / med(f'd.year={y0}') - 1)) + "  (same as test 1: this measure ignores the year slicer)")
    top = F["district_growth"][0]["district_name"]
    w = f"l.district_name='{top}'"
    add("5", f"District = {top} (in a table row or by filtering), no other filter", "Median Price", gbp(med(w)))
    add("5", f"District = {top}", "Price Growth Full Period %", pct(100 * (med(w + f' and d.year={y1}') / med(w + f' and d.year={y0}') - 1)))
    add("5", f"District = {top}", "Median Price vs Region %", pct(100 * (med(w) / med() - 1)))
    fm_all = {r["district_name"]: r for r in F["district_growth_fixed_mix"]}
    reg = next(r for r in F["district_growth_fixed_mix"] if r["area_type"] == "region")
    add("5", f"District = {top}", "Price Growth Fixed Mix %", pct(fm_all[top]["fixed_mix_growth_pct"]) + f"  (first-year median {gbp(fm_all[top]['median_first'])}, reweighted last-year median {gbp(fm_all[top]['median_last_fixed_mix'])})")
    add("6", "No filters (the whole region)", "Price Growth Fixed Mix %", pct(reg["fixed_mix_growth_pct"]) + f"  (reweighted last-year median {gbp(reg['median_last_fixed_mix'])})")
    add("6", f"Year slicer = {y1}, District = {top}", "Price Growth Fixed Mix %", pct(fm_all[top]["fixed_mix_growth_pct"]) + "  (same as test 5: this measure ignores the year slicer)")
    # Share of Sales %: a table with property type on the rows and NO property type slicer, year slicer = last year
    for ptype in [r[0] for r in q("select property_type_name from dim_property_type order by property_type_key")]:
        w = f"p.property_type_name='{ptype}' and d.year={y1}"
        setup = f"Table with Property type on the rows, no Property type slicer, Year slicer = {y1}: row {ptype}"
        add("7", setup, "Sales Count", f"{cnt(w):,}")
        add("7", setup, "Median Price", gbp(med(w)))
        add("7", setup, "Share of Sales %", pct(100 * cnt(w) / cnt(f'd.year={y1}'), False))
    add("8", f"Property type slicer = Terraced, Year slicer = {y1}", "Share of Sales %", "100.0%  (correct: ALLSELECTED keeps the slicer, so the only selected type is the whole)")
    L = ["# Expected numbers for the dashboard", "",
         "Use this to check the Power BI measures. Set the slicers as shown and read the measure in a card or table. "
         "Every value below was computed by SQL on `model/*.csv`, not by Power BI, so a match means the DAX does what the SQL does. "
         "Tests 5 and 6 (fixed mix) are the ones most likely to need debugging: the DAX for it is the longest measure.", "",
         "| Test | Set up | Measure | Expected value |", "|---|---|---|---|"]
    L += [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in rows]
    return "\n".join(L) + "\n"


def readme_blocks():
    """The two generated blocks of README.md: the short answer and the check counts."""
    y0, y1 = F["years"]
    dg = F["district_growth"]
    fm_rows = [r for r in F["district_growth_fixed_mix"] if r["area_type"] == "district"]
    by_year = {r["year"]: r for r in F["region_by_year"]}
    top = dg[0]["district_name"]
    fm = {r["district_name"]: r["fixed_mix_growth_pct"] for r in fm_rows}
    rank = {r["district_name"]: i + 1 for i, r in enumerate(fm_rows)}
    growth = 100 * (by_year[y1]["median_price"] / by_year[y0]["median_price"] - 1)
    answer = (f"**Short answer, from `REPORT.md`:** the region's median price rose {growth:.1f}% from {y0} to {y1}. "
              f"{top} has the highest headline rise ({pct(dg[0]['growth_pct'])}), but at a fixed mix of property types it rises {pct(fm[top])} "
              f"and ranks number {rank[top]}. The fixed-mix leaders are {fm_rows[0]['district_name']} ({pct(fm_rows[0]['fixed_mix_growth_pct'])}), "
              f"{fm_rows[1]['district_name']} ({pct(fm_rows[1]['fixed_mix_growth_pct'])}) and {fm_rows[2]['district_name']} ({pct(fm_rows[2]['fixed_mix_growth_pct'])}).")
    with open(C.CHECKS / "quality_report.csv", newline="", encoding="utf-8") as f:
        qc = list(csv.DictReader(f))
    npass = sum(r["status"] == "PASS" for r in qc)
    txt = (C.CHECKS / "quality_report.md").read_text(encoding="utf-8")
    st = re.search(r"Self-test: (\d+) of (\d+) deliberate faults", txt)
    checks = (f"Last run: {npass} of {len(qc)} data-quality checks pass, and the self-test caught {st.group(1)} of {st.group(2)} deliberate faults "
              f"(`checks/quality_report.md`).")
    return answer, checks


def interview_qa():
    """study/INTERVIEW_QA.md: private preparation notes. Numbers come from findings/*.json and checks/*.json."""
    y0, y1 = F["years"]
    dg = F["district_growth"]
    fm_rows = [r for r in F["district_growth_fixed_mix"] if r["area_type"] == "district"]
    fm_rank = {r["district_name"]: i + 1 for i, r in enumerate(fm_rows)}
    top = dg[0]
    fmtop = next(r for r in fm_rows if r["district_name"] == top["district_name"])
    boot_fm = {b["area"]: b for b in F["bootstrap_fixed_mix"]}
    ons = json.loads((C.CHECKS / "ons_summary.json").read_text(encoding="utf-8"))
    o22, o24, ov = ons["current"]["2022"], ons["current"]["2024"], ons["vintage_sep2023"]
    with open(C.CHECKS / "quality_report.csv", newline="", encoding="utf-8") as f:
        n_checks = len(list(csv.DictReader(f)))
    summ = json.loads((C.CHECKS / "build_summary.json").read_text(encoding="utf-8"))
    n_fact = list(summ.values())[-1]
    n_raw = list(summ.values())[0]
    n_b = summ["2 dropped: category B (non-standard sale)"]
    n_small = summ["3 dropped: price under 10000"]
    second = fm_rows[1]
    return f"""# Interview preparation: questions and answers (private)

Private notes for you. Do not publish this folder. The answers are written in the first person so you can say them aloud; every number was filled in by code from this run (`findings/`, `checks/`), so if you change the data, rebuild and re-read them. Questions 11 to 14 are the hardest ones, so practise those most.

**1. Why a star schema and not one big flat table?**
A flat table repeats the district name, month name and property type on all {n_fact:,} rows. A star stores each description once in a small dimension and links it to the fact table by a key. The benefits are: smaller file, faster slicers, one place to fix a name, one shared date table for every time calculation, and new attributes added as a new dimension without touching the facts. A flat table is fine for a quick one-off, but it does not scale and it invites inconsistent definitions.

**2. What is the grain of your fact table, and why does it matter?**
One row per registered sale. Stating the grain first fixes what a row means, so `COUNTROWS` is the number of sales and `SUM(price)` is money paid. If the grain is unclear, measures double count or mix levels. I also checked that `transaction_id` is unique, which proves the grain holds.

**3. Why did you use the median price, not the average?**
House prices are skewed: a few very expensive sales pull the average up. The median is the middle sale, so it says what a typical buyer paid. The ONS house price statistics report the median for the same reason, which also let me check my numbers against theirs. I still built Average Price and show it in the tooltip, so you can see the gap.

**4. Why integer surrogate keys and a date dimension?**
Integer keys are small and fast to join, and they do not break if an official name changes (the ONS code stays in the dimension as the natural key). The date dimension has one row for every day with no gaps. Time-intelligence functions such as `SAMEPERIODLASTYEAR` need a complete, marked date table, and it gives me year, quarter and month columns once for every measure.

**5. Explain filter context and CALCULATE.**
Filter context is the set of filters on a cell: the slicers, the row (say Preston) and the column (say 2024). A measure is always evaluated inside that set. `CALCULATE` changes the filter context for one calculation. Example from this project: `Median Price vs Region %` divides a district's median by `CALCULATE([Median Price], REMOVEFILTERS(dim_location))`, which is the same median with the district filter removed, so one table row can hold both numbers.

**6. Why do the growth bar charts not react to the Year slicer?**
On purpose. `Price Growth Full Period %` and `Price Growth Fixed Mix %` use `REMOVEFILTERS(dim_date)` so they always compare the first year with the last year. If they reacted to the slicer, picking 2024 alone would leave only one year to compare. They still react to the other slicers and to the district on each bar.

**7. How does Median Price YoY % work, and why the HASONEVALUE?**
`SAMEPERIODLASTYEAR` shifts the date filter back one year, `CALCULATE` evaluates the median there, and `DIVIDE` gives the percentage change. With three years selected "same period last year" is not meaningful, so `HASONEVALUE(dim_date[year])` makes the measure blank unless exactly one year is in context. A blank is better than a wrong number. `DIVIDE` also returns blank, not an error, for {y0}, which has no earlier year. `Median Price PY` has the same guard.

**8. Measure or calculated column? Why are your measures not columns?**
A column is calculated once per row when the data loads and stored. A measure is calculated when the visual is drawn, in the current filter context, and takes no space. A median or a growth rate cannot be a column because the right answer changes with the filters. I used columns only in the dimensions (the data itself) and measures for every number on the report.

**9. How do you know the data and the numbers are right?**
Four layers. First, the build writes down where every raw row went (raw rows = rows kept + rows dropped by each rule). Second, {n_checks} checks run on the exported CSVs: unique keys, no orphan fact rows, no unused dimension rows, no nulls, and totals (count, sum of price, counts per year and per type) matched to an independent query on the raw file. Third, I tested the tests: the self-test breaks the model in several ways and each break turns the right check red. Fourth, I compared every district's median and sale count with the ONS published figures: in {y0} the largest gap in a median is {o22['max_abs_median_gap_pct']:.2f}% and in {y1} it is {o24['max_abs_median_gap_pct']:.2f}%.

**10. What did you leave out, and what is the weakness of your conclusion?**
Left out: category B sales (repossessions and other non-market transfers, {n_b:,} of {n_raw:,} raw rows), {n_small} sales under £10,000, and all addresses and postcodes. The counts are in `checks/build_summary.json`. I also mapped six old Cumbria district names to the two new districts, because without that those sales would vanish from the join (check G02 would turn red). The main weakness: a median ignores the size and quality of homes. In {top['district_name']} the headline median rose {top['growth_pct']:.1f}%, but holding the mix of property types fixed it rose {fmtop['fixed_mix_growth_pct']:.1f}%. The control only covers four property types, and three years of prices without inflation adjustment is a short window. A better model would use price per square metre from EPC floor-area data, or a regression, and adjust for inflation.

**11. (Hard) Your headline says {top['growth_pct']:.1f}% and your fixed-mix says {fmtop['fixed_mix_growth_pct']:.1f}%. Why are they different, and is the {fmtop['fixed_mix_growth_pct']:.1f}% comparable with the {top['growth_pct']:.1f}%?**
Both are a median divided by a median, so yes. The headline compares the {y0} median with the {y1} median of whatever was sold. The fixed-mix number gives each {y1} sale a weight (the type's share of {y0} sales divided by its share of {y1} sales) so the {y1} sales look like the {y0} mix of detached, semi-detached, terraced and flat, then takes the weighted median. An earlier version of mine averaged the growth of the four type medians, which is not a median of anything, and gave a figure that could not be compared with the headline. I replaced it.

**12. (Hard) Is that growth real or only nominal?**
Nominal. I did not adjust for inflation. Over three years of 2022 to 2024 prices a real figure would be lower, and the ranking could change little because inflation hits every district alike, but I have not tested that. To adjust I would deflate by CPI or use the UK House Price Index as a deflator.

**13. (Hard) Why does `SAMEPERIODLASTYEAR` need a marked date table?**
It needs a continuous column of dates with no gaps to shift by a year. Marking `dim_date[date]` as the date table tells Power BI which column to trust and turns off the hidden automatic date tables. In the project files this is `dataCategory: Time` on the table and `isKey` on the `date` column. If it is not marked, or if the column is text, time-intelligence measures return blank or the wrong period. I have not yet confirmed this in Power BI Desktop itself: the files are checked by Microsoft's parser, not by Desktop.

**14. (Hard) Who else has published this, and does your answer agree?**
The ONS publishes median price paid by local authority. For all {o22['districts']} districts in {y0} and {y1} my median is within {max(o22['max_abs_median_gap_pct'], o24['max_abs_median_gap_pct']):.2f}% of theirs and my sale count within {max(o22['max_abs_sales_gap_pct'], o24['max_abs_sales_gap_pct']):.1f}% (`checks/ons_reconciliation.md`). An older ONS file from September 2023 gave a {ov['mean_abs_median_gap_pct']:.1f}% average gap, up to {ov['worst_gap_pct']:+.1f}% in {ov['worst_area']}; its sale counts were lower, and my explanation (not tested) is the data cut-off. The UK HPI is not a fair comparison: it uses a geometric mean of hedonic-regression predicted prices, not a median. What I have not done is compare the fixed-mix figure to any outside number: ONS does not publish a mix-adjusted district growth.

**15. (Hard) Is {top['district_name']} really the fastest, and is your top five reliable?**
No to both, and I say so in the report. On the headline measure {top['district_name']} is first; at a fixed mix it is number {fm_rank[top['district_name']]}. The fixed-mix leaders are {fm_rows[0]['district_name']} ({fm_rows[0]['fixed_mix_growth_pct']:+.1f}%) and {second['district_name']} ({second['fixed_mix_growth_pct']:+.1f}%), but the 95% bootstrap range of {second['district_name']} is {boot_fm[second['district_name']]['ci_low_pct']}% to {boot_fm[second['district_name']]['ci_high_pct']}%, which overlaps {top['district_name']}'s {boot_fm[top['district_name']]['ci_low_pct']}% to {boot_fm[top['district_name']]['ci_high_pct']}%. I would call the top five a group, not a ranking.
"""


def private_status():
    return """# Before you show this project (private)

Do not publish this folder (`study/` is in `.gitignore`).

**What is NOT verified, and you must do before you say it works:**

1. Nobody has opened `powerbi/P2_Land_Registry.pbip` in Power BI Desktop. The files pass Microsoft's schema checks and Microsoft's TMDL parser, but that does not prove Desktop opens them or draws the visuals.
2. The DAX measures have never been run. The expected values in `checks/EXPECTED_NUMBERS.md` come from SQL. The most likely to need a fix is `Price Growth Fixed Mix %` (the longest one).
3. The report page layout was written as text, never seen.

**To do, in this order:**

1. `python run_all.py --set-data-folder`, then open the `.pbip` in Power BI Desktop (preview features for TMDL and PBIR may need switching on).
2. Work through `DASHBOARD_GUIDE.md` section 4 and tick each expected number. Fix any measure that differs.
3. Build the page yourself from section 5. Then take a screenshot and add it to the README.
4. Only then add a line to the public README saying you opened it in Desktop and the numbers matched.

**Practise:** `INTERVIEW_QA.md`, questions 11 to 15 first.
"""


def inject(path, marker, body):
    import re
    s = path.read_text(encoding="utf-8")
    pat = re.compile(rf"(<!-- {marker}:START -->).*?(<!-- {marker}:END -->)", re.S)
    assert pat.search(s), f"{path.name} has no {marker} markers"
    path.write_text(pat.sub(lambda m: f"{m.group(1)}\n{body}\n{m.group(2)}", s), encoding="utf-8")


def main():
    (C.ROOT / "study").mkdir(exist_ok=True)
    (C.ROOT / "REPORT.md").write_text(report(), encoding="utf-8")
    answer, checks = readme_blocks()
    inject(C.ROOT / "README.md", "ANSWER", answer)
    inject(C.ROOT / "README.md", "CHECKS", checks)
    (C.ROOT / "study" / "INTERVIEW_QA.md").write_text(interview_qa(), encoding="utf-8")
    (C.ROOT / "study" / "START_HERE_PRIVATE.md").write_text(private_status(), encoding="utf-8")
    exp = expected()
    (C.CHECKS / "EXPECTED_NUMBERS.md").write_text(exp, encoding="utf-8")
    table = "\n".join(exp.splitlines()[exp.splitlines().index("| Test | Set up | Measure | Expected value |"):])
    guide = C.ROOT / "study" / "DASHBOARD_GUIDE.md"
    if guide.exists():
        inject(guide, "EXPECTED", table)
    words = len((C.ROOT / "REPORT.md").read_text(encoding="utf-8").split())
    print(f"[render_docs] wrote REPORT.md ({words} words) and checks/EXPECTED_NUMBERS.md")


if __name__ == "__main__":
    main()
