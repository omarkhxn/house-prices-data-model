"""Optional check (not part of run_all): validate every Power BI report/project JSON file against
Microsoft's published JSON schemas (https://github.com/microsoft/json-schemas).
Needs internet and:  pip install jsonschema referencing

Usage:
  python scripts/validate_pbip_schemas.py             validate powerbi/ (exit 1 if any file is invalid)
  python scripts/validate_pbip_schemas.py --selftest  also prove the validator can fail: it breaks copies of the
                                                      project in three ways and every copy must be rejected
"""
import json, shutil, sys, tempfile, urllib.request
from pathlib import Path

from jsonschema import Draft7Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT7

BASE = "https://developer.microsoft.com/json-schemas/"
RAW = "https://raw.githubusercontent.com/microsoft/json-schemas/main/"
ROOT = Path(__file__).resolve().parent.parent / "powerbi"
_cache = {}


def fetch(uri):
    if uri not in _cache:
        with urllib.request.urlopen(RAW + uri[len(BASE):], timeout=60) as r:
            _cache[uri] = json.load(r)
    return _cache[uri]


def retrieve(uri):
    return Resource.from_contents(fetch(uri), default_specification=DRAFT7)


def validate_folder(root, quiet=False):
    """Returns (files checked, list of invalid file names)."""
    registry = Registry(retrieve=retrieve)
    bad, n = [], 0
    for f in sorted(p for p in root.rglob("*") if p.suffix in {".json", ".pbir", ".pbism", ".pbip"}):
        data = json.loads(f.read_text(encoding="utf-8"))
        errs = sorted(Draft7Validator(fetch(data["$schema"]), registry=registry).iter_errors(data), key=lambda e: list(e.path))
        n += 1
        if not quiet:
            print(("INVALID " if errs else "valid   ") + str(f.relative_to(root)))
            for e in errs[:5]:
                print("    ", list(e.path), e.message[:160])
        if errs:
            bad.append(str(f.relative_to(root)))
    return n, bad


def mutate(path, fn):
    data = json.loads(path.read_text(encoding="utf-8"))
    fn(data)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


# (what is broken, file, change). Each broken copy must be rejected by the schemas.
BREAKS = [
    ("a visual position x is the text 'left'", "definition/pages/overview/visuals/card_median/visual.json", lambda d: d["position"].update(x="left")),
    ("pageOrder is a string, not a list", "definition/pages/pages.json", lambda d: d.update(pageOrder="overview")),
    ("a visual has no 'position' (a required property)", "definition/pages/overview/visuals/card_sales/visual.json", lambda d: d.pop("position")),
]


def selftest():
    ok = True
    n, bad = validate_folder(ROOT, quiet=True)
    print(f"selftest: untouched project: {n} files, {len(bad)} invalid (must be 0)")
    ok &= not bad
    for what, rel, fn in BREAKS:
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "powerbi"
            shutil.copytree(ROOT, copy)
            mutate(copy / "P2_Land_Registry.Report" / rel, fn)
            _, bad = validate_folder(copy, quiet=True)
            caught = len(bad) == 1
            print(f"selftest: broken copy ({what}): {'REJECTED ' + bad[0] if caught else 'NOT rejected'}")
            ok &= caught
    print("selftest: " + ("OK, the validator can fail" if ok else "FAILED"))
    return ok


def main():
    n, bad = validate_folder(ROOT)
    print(f"validated {n} files, {len(bad)} with problems")
    ok = not bad
    if "--selftest" in sys.argv:
        ok = selftest() and ok
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
