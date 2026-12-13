"""Run Microsoft's TMDL parser on the real model files, then on three deliberately broken copies.
The real model must parse with the expected counts; every broken copy must be rejected.
Needs the .NET 8 SDK (`dotnet` on the PATH, or set DOTNET to its full path) and internet the first time (NuGet).
Usage:  python tools/tmdl_check/selftest.py
"""
import os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DEFINITION = ROOT / "powerbi" / "P2_Land_Registry.SemanticModel" / "definition"
sys.path.insert(0, str(ROOT / "scripts"))
from measures import MEASURES  # noqa: E402

DOTNET = os.environ.get("DOTNET", "dotnet")


def edit(path, old, new):
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{path.name}: {old!r} not found"
    with open(path, "w", encoding="utf-8", newline="\n") as f:    # Path.write_text has no newline argument before Python 3.10
        f.write(text.replace(old, new, 1))


def parse(folder):
    r = subprocess.run([DOTNET, "run", "--project", str(HERE), "--", str(folder)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def broken_copies(tmp):
    """(what is broken, folder)"""
    out = []
    a = Path(tmp) / "unknown_keyword"
    shutil.copytree(DEFINITION, a)
    edit(a / "tables" / "dim_tenure.tmdl", "	column tenure_name", "	columnn tenure_name")
    out.append(("an unknown keyword ('columnn') in dim_tenure.tmdl", a))
    b = Path(tmp) / "bad_relationship"
    shutil.copytree(DEFINITION, b)
    edit(b / "relationships.tmdl", "toColumn: dim_tenure.tenure_key", "toColumn: dim_tenure.no_such_column")
    out.append(("a relationship to a column that does not exist", b))
    c = Path(tmp) / "bad_indent"
    shutil.copytree(DEFINITION, c)
    edit(c / "tables" / "dim_new_build.tmdl", "\t\tdataType: int64", "\t\t\t\t\tdataType: int64")
    out.append(("a property indented too deep in dim_new_build.tmdl", c))
    return out


def main():
    code, text = parse(DEFINITION)
    tables = len(re.findall(r"^  table ", text, re.M))
    measures = len(re.findall(r"^     measure ", text, re.M))
    rels = len(re.findall(r"^  relationship ", text, re.M))
    ok_real = code == 0 and "PARSED OK" in text and (tables, measures, rels) == (6, len(MEASURES), 5)
    print(f"real model: {'PARSED OK' if code == 0 else 'FAILED'}: {tables} tables, {measures} measures, {rels} relationships "
          f"(expected 6, {len(MEASURES)}, 5) -> {'OK' if ok_real else 'WRONG'}")
    ok = ok_real
    with tempfile.TemporaryDirectory() as tmp:
        for what, folder in broken_copies(tmp):
            code, text = parse(folder)
            rejected = code != 0 and "PARSE FAILED" in text
            first = next((ln for ln in text.splitlines() if "PARSE FAILED" in ln), "")[:110]
            print(f"broken copy ({what}): {'REJECTED: ' + first if rejected else 'NOT rejected'}")
            ok &= rejected
    print("selftest: " + ("OK, the parser check can fail" if ok else "FAILED"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
