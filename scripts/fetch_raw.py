"""Step 1. Download the raw data and cut it to the project subset.

Land Registry Price Paid Data: three national yearly files (about 500 MB), cut to one region.
ONS lookup: local authority district (LAD) to region, April 2025.
Skipped when the subset already exists, unless --refresh is given.
"""
import csv, hashlib, json, sys, tempfile, urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import duckdb
import config as C


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url, dest):
    print(f"  downloading {url}")
    urllib.request.urlretrieve(url, dest)
    print(f"    {Path(dest).stat().st_size / 1e6:,.0f} MB")


def fetch_ons():
    with urllib.request.urlopen(C.ONS_URL, timeout=60) as r:
        data = json.load(r)
    rows = [f["attributes"] for f in data["features"]]
    if data.get("exceededTransferLimit") or len(rows) < 250:
        sys.exit(f"ONS lookup looks incomplete ({len(rows)} rows)")
    with open(C.ONS_FILE, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["LAD25CD", "LAD25NM", "RGN25CD", "RGN25NM"])
        for a in rows:
            w.writerow([a["LAD25CD"], a["LAD25NM"], a["RGN25CD"], a["RGN25NM"]])
    print(f"  ONS lookup: {len(rows)} districts -> {C.ONS_FILE.name}")


def district_names():
    """Upper-case PPD district names that belong to the chosen region (ONS names plus old-name aliases)."""
    con = duckdb.connect()
    con.execute(f"create view lad as select * from read_csv('{C.ONS_FILE.as_posix()}', header=true)")
    con.execute(f"create view alias as select * from read_csv('{(C.REF / 'district_aliases.csv').as_posix()}', header=true)")
    names = con.execute("""
        select distinct upper(regexp_replace(LAD25NM, '[^A-Za-z ]', '', 'g')) from lad where RGN25NM = ?
        union
        select distinct upper(regexp_replace(a.ppd_district, '[^A-Za-z ]', '', 'g')) from alias a
          join lad l on l.LAD25NM = a.ons_lad_name where l.RGN25NM = ?""", [C.REGION, C.REGION]).fetchall()
    return [n[0] for n in names]


def fetch_ppd():
    names = district_names()
    print(f"  region '{C.REGION}': {len(names)} district names to keep")
    manifest = {"downloaded_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "files": []}
    with tempfile.TemporaryDirectory() as tmp:
        parts = []
        for y in C.YEARS:
            url = C.PPD_URL.format(year=y)
            dest = Path(tmp) / f"pp-{y}.csv"
            download(url, dest)
            manifest["files"].append({"url": url, "bytes": dest.stat().st_size, "sha256": sha256(dest)})
            parts.append(dest.as_posix())
        con = duckdb.connect()
        cols = {c: "VARCHAR" for c in C.PPD_COLUMNS}
        cols["price"] = "BIGINT"
        con.execute("create table names(n varchar)")
        con.executemany("insert into names values (?)", [(n,) for n in names])
        keep = ", ".join(C.PPD_KEEP)
        con.execute(f"""
            copy (select {keep} from read_csv({parts}, header=false, columns={cols})
                  where upper(regexp_replace(district, '[^A-Za-z ]', '', 'g')) in (select n from names)
                  order by date_of_transfer, transaction_id)
            to '{C.PPD_SUBSET.as_posix()}' (header, delimiter ',')""")
        total = con.execute(f"select count(*) from read_csv({parts}, header=false, columns={cols})").fetchone()[0]
    kept = duckdb.connect().execute(f"select count(*) from read_csv('{C.PPD_SUBSET.as_posix()}')").fetchone()[0]
    manifest["national_rows_downloaded"] = total
    manifest["subset_rows_kept"] = kept
    manifest["subset_file"] = C.PPD_SUBSET.name
    manifest["subset_sha256"] = sha256(C.PPD_SUBSET)
    C.MANIFEST.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"  kept {kept:,} of {total:,} national rows -> {C.PPD_SUBSET.name}")


def main():
    refresh = "--refresh" in sys.argv
    C.RAW.mkdir(parents=True, exist_ok=True)
    if C.PPD_SUBSET.exists() and C.ONS_FILE.exists() and not refresh:
        print(f"[fetch_raw] raw data already present, skipping download ({C.PPD_SUBSET.name}). Use --refresh to download again.")
        return
    print("[fetch_raw] downloading raw data")
    fetch_ons()
    fetch_ppd()


if __name__ == "__main__":
    main()
