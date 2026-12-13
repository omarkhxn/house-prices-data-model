"""Step 2. Build the star schema from the raw files and write the CSVs Power BI will read."""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import duckdb
import config as C

MIN_PRICE = 10000
TABLES = ["dim_date", "dim_location", "dim_property_type", "dim_tenure", "dim_new_build", "fact_sales"]
SQL_FILES = ["00_staging", "01_dim_date", "02_dim_location", "03_dim_small", "04_fact_sales", "05_build_summary"]


def render(sql, alias_file=None):
    tokens = {"PPD_FILE": C.PPD_SUBSET.as_posix(), "ONS_FILE": C.ONS_FILE.as_posix(),
              "ALIAS_FILE": (alias_file or C.REF / "district_aliases.csv").as_posix(), "REGION": C.REGION,
              "MIN_PRICE": str(MIN_PRICE)}
    for k, v in tokens.items():
        sql = sql.replace("{{" + k + "}}", v)
    return sql


def build(con, alias_file=None, quiet=False):
    """Run the build SQL on an open connection. alias_file lets the quality self-test build a model with a
    deliberately broken reference file."""
    for name in SQL_FILES:
        con.execute(render((C.SQL / f"{name}.sql").read_text(encoding="utf-8"), alias_file))
        if not quiet:
            print(f"[build_model] ran sql/{name}.sql")


def main():
    C.MODEL.mkdir(exist_ok=True)
    C.CHECKS.mkdir(exist_ok=True)
    con = duckdb.connect()  # in memory: the CSVs below are the product
    build(con)
    for t in TABLES:
        con.execute(f"copy (select * from {t} order by 1) to '{(C.MODEL / (t + '.csv')).as_posix()}' (header, delimiter ',')")
        n = con.execute(f"select count(*) from {t}").fetchone()[0]
        print(f"[build_model] model/{t}.csv  {n:,} rows")
    summary = con.execute("select step, rows from build_summary order by step").fetchall()
    (C.CHECKS / "build_summary.json").write_text(json.dumps({s: r for s, r in summary}, indent=2), encoding="utf-8")
    for s, r in summary:
        print(f"[build_model]   {s}: {r:,}")


if __name__ == "__main__":
    main()
