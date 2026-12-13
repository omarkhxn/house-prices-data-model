#!/usr/bin/env python3
"""One command rebuilds everything from the raw files:  python run_all.py

  python run_all.py            use the raw data already in data/raw (downloads it first if missing)
  python run_all.py --refresh  download the raw data again from the official sources first
  python run_all.py --set-data-folder  also write this machine's full path to model/ into the Power BI project
                               (the committed project holds a placeholder; the file then belongs to this machine)

Steps: fetch raw -> build star schema CSVs -> data-quality checks -> findings -> Power BI project -> reports.
Needs Python 3.9+ and one package:  pip install duckdb
"""
import subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = [("1/6 fetch raw data", "fetch_raw.py"),
         ("2/6 build star schema", "build_model.py"),
         ("3/6 data-quality checks", "quality_checks.py"),
         ("4/6 findings", "findings.py"),
         ("5/6 Power BI project and docs", "build_pbip.py"),
         ("6/6 report and expected numbers", "render_docs.py")]


def main():
    try:
        import duckdb  # noqa: F401
    except ImportError:
        sys.exit("duckdb is missing. Run:  pip install duckdb")
    flags = {"fetch_raw.py": ["--refresh"] if "--refresh" in sys.argv else [],
             "build_pbip.py": ["--set-data-folder"] if "--set-data-folder" in sys.argv else []}
    t0 = time.time()
    for label, script in STEPS:
        print(f"\n=== {label} ===", flush=True)
        args = [sys.executable, "-I", str(ROOT / "scripts" / script)] + flags.get(script, [])
        if subprocess.run(args, cwd=ROOT).returncode != 0:
            sys.exit(f"\nSTOPPED: {script} failed. Nothing after it was run.")
    print(f"\nALL STEPS OK in {time.time() - t0:.0f}s. Power BI project: powerbi/P2_Land_Registry.pbip "
          "(set the DataFolder parameter, or run again with --set-data-folder).")


if __name__ == "__main__":
    main()
