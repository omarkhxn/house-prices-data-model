"""Step 4. Run the findings queries on the exported CSVs and write findings/*.csv plus findings.json.
Adds a bootstrap range around the headline district growth figures so we do not over-read small gaps."""
import csv, json, random, statistics, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import duckdb
import config as C

OUT = C.ROOT / "findings"
MIN_SALES_FOR_RANKING = 1000     # every district must have at least this many sales in first and last year
BOOTSTRAP_DRAWS = 1000
SEED = 20261210


def connect():
    con = duckdb.connect()
    for t in ["fact_sales", "dim_date", "dim_location", "dim_property_type", "dim_tenure", "dim_new_build"]:
        con.execute(f"create view {t} as select * from read_csv('{(C.MODEL / (t + '.csv')).as_posix()}')")
    return con


def named_queries():
    out, name, buf = {}, None, []
    for line in (C.SQL / "10_findings.sql").read_text(encoding="utf-8").splitlines():
        if line.startswith("-- name:"):
            if name:
                out[name] = "\n".join(buf)
            name, buf = line.split(":", 1)[1].strip(), []
        elif name:
            buf.append(line)
    out[name] = "\n".join(buf)
    return {k: v.replace("{{REGION}}", C.REGION) for k, v in out.items()}


def rows(con, sql):
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def bootstrap_growth(prices0, prices1, rng):
    gs = []
    for _ in range(BOOTSTRAP_DRAWS):
        m0 = statistics.median(rng.choices(prices0, k=len(prices0)))
        m1 = statistics.median(rng.choices(prices1, k=len(prices1)))
        gs.append(100 * (m1 / m0 - 1))
    gs.sort()
    return round(gs[int(0.025 * BOOTSTRAP_DRAWS)], 1), round(gs[int(0.975 * BOOTSTRAP_DRAWS)], 1)


def bootstrap_fixed_mix(first, last, rng):
    """95% range of the fixed-mix growth. first, last: lists of (price, type) sorted by price.
    Each draw resamples both years, rebuilds the type weights from the resample, takes the weighted median
    of the last year (lower and upper median averaged, as in sql/10_findings.sql) and divides by the first-year median."""
    n0, n1 = len(first), len(last)
    out = []
    for _ in range(BOOTSTRAP_DRAWS):
        a = sorted(rng.randrange(n0) for _ in range(n0))     # sorted positions = prices stay sorted
        b = sorted(rng.randrange(n1) for _ in range(n1))
        c0, c1 = {}, {}
        for i in a:
            c0[first[i][1]] = c0.get(first[i][1], 0) + 1
        for i in b:
            c1[last[i][1]] = c1.get(last[i][1], 0) + 1
        both = [t for t in c0 if t in c1]
        N0, N1 = sum(c0[t] for t in both), sum(c1[t] for t in both)
        w = {t: (c0[t] / N0) / (c1[t] / N1) for t in both}
        total = sum(c1[t] * w[t] for t in both)
        cum, lower, upper = 0.0, None, None
        for i in b:
            t = last[i][1]
            if t not in w:
                continue
            cum += w[t]
            if lower is None and cum >= total / 2 - total * 1e-9:
                lower = last[i][0]
            if upper is None and cum > total / 2 + total * 1e-9:
                upper = last[i][0]
                break
        m0 = (first[a[(n0 - 1) // 2]][0] + first[a[n0 // 2]][0]) / 2
        out.append(100 * (((lower + upper) / 2) / m0 - 1))
    out.sort()
    return round(out[int(0.025 * BOOTSTRAP_DRAWS)], 1), round(out[int(0.975 * BOOTSTRAP_DRAWS)], 1)


def main():
    OUT.mkdir(exist_ok=True)
    con = connect()
    result = {}
    for name, sql in named_queries().items():
        result[name] = rows(con, sql)
        with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(result[name][0].keys()))
            w.writeheader(); w.writerows(result[name])
        print(f"[findings] {name}: {len(result[name])} rows")

    dg = result["district_growth"]
    small = [d["district_name"] for d in dg if min(d["sales_first"], d["sales_last"]) < MIN_SALES_FOR_RANKING]
    result["districts_below_sales_floor"] = small
    result["sales_floor"] = MIN_SALES_FOR_RANKING

    # Bootstrap ranges: top 3, bottom 1 and the whole region.
    y0, y1 = con.execute("select min(year), max(year) from dim_date").fetchone()
    result["years"] = [y0, y1]
    rng = random.Random(SEED)

    def prices(where, year):
        q = (f"select f.price from fact_sales f join dim_date d using(date_key) join dim_location l using(location_key) "
             f"where d.year = {year} {where} order by f.price")
        return [r[0] for r in con.execute(q).fetchall()]

    targets = [("North West (all districts)", "")] + [
        (d["district_name"], f"and l.district_name = '{d['district_name']}'") for d in dg[:3] + dg[-1:]]
    boot = []
    for label, where in targets:
        lo, hi = bootstrap_growth(prices(where, y0), prices(where, y1), rng)
        boot.append({"area": label, "ci_low_pct": lo, "ci_high_pct": hi})
        print(f"[findings] bootstrap {label}: {lo} to {hi}")
    result["bootstrap"] = boot

    # Bootstrap for the fixed-mix answer: the top 5 districts on it plus the top 3 on the headline.
    fm = [r for r in result["district_growth_fixed_mix"] if r["area_type"] == "district"]
    names = list(dict.fromkeys([r["district_name"] for r in fm[:5]] + [d["district_name"] for d in dg[:3]]))
    boot_fm = []
    for n in names:
        def typed(year):
            q = (f"select f.price, f.property_type_key from fact_sales f join dim_date d using(date_key) "
                 f"join dim_location l using(location_key) where d.year = {year} and l.district_name = '{n}' order by f.price, f.property_type_key")
            return con.execute(q).fetchall()
        lo, hi = bootstrap_fixed_mix(typed(y0), typed(y1), rng)
        boot_fm.append({"area": n, "ci_low_pct": lo, "ci_high_pct": hi})
        print(f"[findings] bootstrap fixed mix {n}: {lo} to {hi}")
    result["bootstrap_fixed_mix"] = boot_fm
    result["bootstrap_note"] = f"{BOOTSTRAP_DRAWS} resamples, seed {SEED}, 95% range of the growth in median price"
    (OUT / "findings.json").write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    print(f"[findings] wrote {OUT / 'findings.json'}")


if __name__ == "__main__":
    main()
