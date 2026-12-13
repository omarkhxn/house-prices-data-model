"""Step 5. Write the Power BI project (PBIP) as text files and put the measures into the docs.

powerbi/P2_Land_Registry.pbip
  P2_Land_Registry.SemanticModel/   the data model in TMDL (tables, relationships, measures, CSV queries)
  P2_Land_Registry.Report/          the report page in PBIR (one page, 7 visuals + 4 slicers)
The model reads the CSVs from the folder in the DataFolder parameter. The committed files hold a placeholder.
`python run_all.py --set-data-folder` (or this script with that flag) writes the full path of ./model on the
machine it runs on, so that file then belongs to that machine only. Or set the parameter in Power BI
(Home > Transform data > Edit parameters).
"""
import csv, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C
from measures import MEASURES

NAME = "P2_Land_Registry"
SM = C.PBI / f"{NAME}.SemanticModel"
RP = C.PBI / f"{NAME}.Report"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"

# column: (name, TMDL dataType, hidden, sortBy, format)
TABLES = {
    "dim_date": dict(category="Time", cols=[
        ("date_key", "int64", True, None, "0"), ("date", "dateTime", False, None, "dd/mm/yyyy"),
        ("year", "int64", False, None, "0"), ("quarter_number", "int64", True, None, "0"),
        ("quarter_name", "string", False, "quarter_number", None), ("month_number", "int64", True, None, "0"),
        ("month_name", "string", False, "month_number", None), ("month_short", "string", False, "month_number", None),
        ("year_month", "string", False, None, None), ("month_start_date", "dateTime", False, None, "dd/mm/yyyy"),
        ("day_name", "string", False, "day_of_week_number", None), ("day_of_week_number", "int64", True, None, "0")]),
    "dim_location": dict(cols=[
        ("location_key", "int64", True, None, "0"), ("lad_code", "string", False, None, None),
        ("district_name", "string", False, None, None), ("region_code", "string", True, None, None),
        ("region_name", "string", False, None, None)]),
    "dim_property_type": dict(cols=[
        ("property_type_key", "int64", True, None, "0"), ("property_type_code", "string", True, None, None),
        ("property_type_name", "string", False, "property_type_key", None), ("property_group", "string", False, None, None)]),
    "dim_tenure": dict(cols=[
        ("tenure_key", "int64", True, None, "0"), ("tenure_code", "string", True, None, None),
        ("tenure_name", "string", False, "tenure_key", None)]),
    "dim_new_build": dict(cols=[
        ("new_build_key", "int64", True, None, "0"), ("new_build_code", "string", True, None, None),
        ("new_build_name", "string", False, "new_build_key", None)]),
    "fact_sales": dict(cols=[
        ("transaction_id", "string", False, None, None), ("date_key", "int64", True, None, "0"),
        ("location_key", "int64", True, None, "0"), ("property_type_key", "int64", True, None, "0"),
        ("tenure_key", "int64", True, None, "0"), ("new_build_key", "int64", True, None, "0"),
        ("price", "int64", False, None, "\\£#,0")]),
}
M_TYPE = {"int64": "Int64.Type", "string": "type text", "dateTime": "type date"}
RELATIONSHIPS = [("date_key", "dim_date"), ("location_key", "dim_location"), ("property_type_key", "dim_property_type"),
                 ("tenure_key", "dim_tenure"), ("new_build_key", "dim_new_build")]


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:   # Path.write_text has no newline argument before Python 3.10
        f.write(text)


def tmdl_table(name, spec):
    header = [r for r in csv.reader(open(C.MODEL / f"{name}.csv", encoding="utf-8"))][0]
    assert header == [c[0] for c in spec["cols"]], f"{name}: CSV header {header} differs from the column spec"
    out = [f"table {name}"]
    if spec.get("category"):
        out.append(f"\tdataCategory: {spec['category']}")
    out.append("")
    for col, dtype, hidden, sort_by, fmt in spec["cols"]:
        out.append(f"\tcolumn {col}")
        out.append(f"\t\tdataType: {dtype}")
        if hidden:
            out.append("\t\tisHidden")
        if name == "dim_date" and col == "date":
            out.append("\t\tisKey")
        if fmt:
            out.append(f"\t\tformatString: {fmt}")
        out.append("\t\tsummarizeBy: none")
        out.append(f"\t\tsourceColumn: {col}")
        if sort_by:
            out.append(f"\t\tsortByColumn: {sort_by}")
        out.append("")
    if name == "fact_sales":
        for m in MEASURES:
            out.append(f"\t/// {m['meaning']}")
            dax_lines = m["dax"].split("\n")
            if len(dax_lines) == 1:
                out.append(f"\tmeasure '{m['name']}' = {dax_lines[0]}")
            else:
                out.append(f"\tmeasure '{m['name']}' =")
                out += [f"\t\t\t{ln}" for ln in dax_lines]
            out.append(f"\t\tformatString: {m['fmt']}")
            out.append(f"\t\tdisplayFolder: {m['folder']}")
            out.append("")
    types = ", ".join(f'{{"{c[0]}", {M_TYPE[c[1]]}}}' for c in spec["cols"])
    out += [f"\tpartition {name} = m", "\t\tmode: import", "\t\tsource =", "\t\t\t\tlet",
            f'\t\t\t\t    Source = Csv.Document(File.Contents(DataFolder & "{CSV_SEP}{name}.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
            "\t\t\t\t    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
            f'\t\t\t\t    Typed = Table.TransformColumnTypes(Promoted, {{{types}}}, "en-US")',
            "\t\t\t\tin", "\t\t\t\t    Typed", ""]
    return "\n".join(out)


CSV_SEP = "\\"   # Power BI Desktop runs on Windows, so the file path inside the model always uses a backslash
PLACEHOLDER = "C:\\path\\to\\p2-data-model\\model"


def build_model(set_data_folder=False):
    write(SM / "definition.pbism", json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.0", "settings": {}}, indent=2) + "\n")
    write(SM / "definition" / "database.tmdl", "database P2_Land_Registry\n\tcompatibilityLevel: 1600\n")
    refs = "\n".join(f"ref table {t}" for t in TABLES)
    write(SM / "definition" / "model.tmdl",
          "model Model\n\tculture: en-GB\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tdiscourageImplicitMeasures\n\n"
          f"{refs}\n\nref expression DataFolder\n")
    write(SM / "definition" / "expressions.tmdl",
          f'expression DataFolder = "{str(C.MODEL) if set_data_folder else PLACEHOLDER}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n')
    rels = [f"relationship fact_sales_to_{d}\n\tfromColumn: fact_sales.{k}\n\ttoColumn: {d}.{k}\n" for k, d in RELATIONSHIPS]
    write(SM / "definition" / "relationships.tmdl", "\n".join(rels))
    for t, spec in TABLES.items():
        write(SM / "definition" / "tables" / f"{t}.tmdl", tmdl_table(t, spec))


# ---------- report (PBIR) ----------
def col(table, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": prop}}


def meas(prop):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "fact_sales"}}, "Property": prop}}


# 13 Dec 2026, seen in Power BI Desktop 2.160: without a display name, slicer headers and axis titles showed the raw
# column names (property_type_name, year_month, district_name). Measures already have readable names.
DISPLAY = {"year": "Year", "property_type_name": "Property type", "new_build_name": "New build or existing",
           "tenure_name": "Tenure", "year_month": "Month", "district_name": "District"}


def proj(field, table, prop):
    p = {"field": field, "queryRef": f"{table}.{prop}", "nativeQueryRef": prop}
    if prop in DISPLAY:
        p["displayName"] = DISPLAY[prop]
    return p


def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def visual(name, vtype, x, y, w, h, z, roles, title=None, sort=None, objects=None):
    qs = {}
    for role, items in roles.items():
        qs[role] = {"projections": [proj(f, t, p) for f, t, p in items]}
    q = {"queryState": qs}
    if sort:
        f, direction = sort
        q["sortDefinition"] = {"sort": [{"field": f, "direction": direction}], "isDefaultSort": True}
    v = {"visualType": vtype, "query": q, "drillFilterOtherVisuals": True}
    if title:
        v["visualContainerObjects"] = {"title": [{"properties": {"show": lit("true"), "text": lit(f"'{title}'")}}]}
    if objects:
        v["objects"] = objects
    return {"$schema": f"{SCHEMA}/visualContainer/2.0.0/schema.json", "name": name,
            "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z}, "visual": v}


def build_report():
    write(C.PBI / f"{NAME}.pbip", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
        "settings": {"enableAutoRecovery": True}}, indent=2) + "\n")
    write(RP / "definition.pbir", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}}, indent=2) + "\n")
    d = RP / "definition"
    write(d / "version.json", json.dumps({"$schema": f"{SCHEMA}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"}, indent=2) + "\n")
    write(d / "report.json", json.dumps({
        "$schema": f"{SCHEMA}/report/3.0.0/schema.json",
        "themeCollection": {"baseTheme": {"name": "CY24SU10", "type": "SharedResources", "reportVersionAtImport": {"visual": "1.8.0", "report": "2.0.0", "page": "1.3.0"}}},
        "settings": {"useStylableVisualContainerHeader": True}}, indent=2) + "\n")
    write(d / "pages" / "pages.json", json.dumps({"$schema": f"{SCHEMA}/pagesMetadata/1.0.0/schema.json",
                                                  "pageOrder": ["overview"], "activePageName": "overview"}, indent=2) + "\n")
    write(d / "pages" / "overview" / "page.json", json.dumps({
        "$schema": f"{SCHEMA}/page/2.0.0/schema.json", "name": "overview",
        "displayName": "North West house prices 2022-2024", "displayOption": "FitToPage", "height": 720, "width": 1280}, indent=2) + "\n")

    # the slicer's title already names it, so its header (the field name again) is hidden
    dropdown = {"data": [{"properties": {"mode": lit("'Dropdown'")}}], "header": [{"properties": {"show": lit("false")}}]}
    by_growth_desc = (meas("Price Growth Full Period %"), "Descending")
    by_fixed_desc = (meas("Price Growth Fixed Mix %"), "Descending")
    visuals = [
        visual("slicer_year", "slicer", 16, 12, 200, 56, 0, {"Values": [(col("dim_date", "year"), "dim_date", "year")]},
               title="Year", objects=dropdown),
        visual("slicer_type", "slicer", 232, 12, 280, 56, 1, {"Values": [(col("dim_property_type", "property_type_name"), "dim_property_type", "property_type_name")]},
               title="Property type", objects=dropdown),
        visual("slicer_new_build", "slicer", 528, 12, 220, 56, 2, {"Values": [(col("dim_new_build", "new_build_name"), "dim_new_build", "new_build_name")]},
               title="New build or existing", objects=dropdown),
        visual("slicer_tenure", "slicer", 764, 12, 200, 56, 3, {"Values": [(col("dim_tenure", "tenure_name"), "dim_tenure", "tenure_name")]},
               title="Tenure", objects=dropdown),
        visual("card_median", "card", 16, 80, 300, 96, 4, {"Values": [(meas("Median Price"), "fact_sales", "Median Price")]}, title="Median price"),
        visual("card_sales", "card", 332, 80, 300, 96, 5, {"Values": [(meas("Sales Count"), "fact_sales", "Sales Count")]}, title="Number of sales"),
        visual("line_median", "lineChart", 16, 192, 616, 250, 6, {
            "Category": [(col("dim_date", "year_month"), "dim_date", "year_month")],
            "Y": [(meas("Median Price"), "fact_sales", "Median Price")]}, title="Median price by month"),
        visual("col_type", "clusteredColumnChart", 648, 192, 616, 250, 7, {
            "Category": [(col("dim_property_type", "property_type_name"), "dim_property_type", "property_type_name")],
            "Y": [(meas("Median Price"), "fact_sales", "Median Price")],
            "Tooltips": [(meas("Sales Count"), "fact_sales", "Sales Count"), (meas("Share of Sales %"), "fact_sales", "Share of Sales %"),
                         (meas("Average Price"), "fact_sales", "Average Price"), (meas("Total Sales Value"), "fact_sales", "Total Sales Value")]},
               title="Median price by property type"),
        visual("bar_fixed_mix", "clusteredBarChart", 16, 458, 408, 250, 8, {
            "Category": [(col("dim_location", "district_name"), "dim_location", "district_name")],
            "Y": [(meas("Price Growth Fixed Mix %"), "fact_sales", "Price Growth Fixed Mix %")]},
               title="The answer: price growth at a fixed home mix", sort=by_fixed_desc),
        visual("bar_growth", "clusteredBarChart", 440, 458, 408, 250, 9, {
            "Category": [(col("dim_location", "district_name"), "dim_location", "district_name")],
            "Y": [(meas("Price Growth Full Period %"), "fact_sales", "Price Growth Full Period %")]},
               title="Headline median price growth (not mix-adjusted)", sort=by_growth_desc),
        visual("table_district", "tableEx", 864, 458, 400, 250, 10, {
            "Values": [(col("dim_location", "district_name"), "dim_location", "district_name"),
                       (meas("Sales Count"), "fact_sales", "Sales Count"),
                       (meas("Median Price"), "fact_sales", "Median Price"),
                       (meas("Median Price YoY %"), "fact_sales", "Median Price YoY %"),
                       (meas("Price Growth Fixed Mix %"), "fact_sales", "Price Growth Fixed Mix %"),
                       (meas("Median Price vs Region %"), "fact_sales", "Median Price vs Region %")]},
               title="District detail"),
    ]
    for v in visuals:
        write(d / "pages" / "overview" / "visuals" / v["name"] / "visual.json", json.dumps(v, indent=2) + "\n")


def inject(path, marker, body):
    s = path.read_text(encoding="utf-8")
    pat = re.compile(rf"(<!-- {marker}:START -->).*?(<!-- {marker}:END -->)", re.S)
    assert pat.search(s), f"{path.name} has no {marker} markers"
    path.write_text(pat.sub(lambda m: f"{m.group(1)}\n{body}\n{m.group(2)}", s), encoding="utf-8")


def dax_block(m):
    body = "\n".join("    " + ln for ln in m["dax"].split("\n"))
    return f"```dax\n{m['name']} =\n{body}\n```"


def measures_md():
    out = []
    for i, m in enumerate(MEASURES, 1):
        out += [f"### {i}. {m['name']}", "", dax_block(m), "",
                f"- **In plain English:** {m['meaning']}",
                f"- **Why it exists:** {m['why']}",
                f"- **Format:** `{m['fmt'].replace(chr(92), '')}`. **Display folder:** {m['folder']}", ""]
    return "\n".join(out)


def measures_steps_md():
    out = []
    for i, m in enumerate(MEASURES, 1):
        out += [f"**Measure {i}: {m['name']}**", "", dax_block(m), "",
                f"Format: `{m['fmt'].replace(chr(92), '')}`. Display folder: {m['folder']}. {m['meaning']}", ""]
    return "\n".join(out)


def main():
    set_folder = "--set-data-folder" in sys.argv
    build_model(set_folder)
    build_report()
    for doc, fn in [(C.ROOT / "MODEL.md", measures_md), (C.ROOT / "study" / "DASHBOARD_GUIDE.md", measures_steps_md)]:
        if doc.exists():
            inject(doc, "MEASURES", fn())
    n = sum(1 for _ in C.PBI.rglob("*") if _.is_file())
    print(f"[build_pbip] wrote {n} files under powerbi/ ; DataFolder = {str(C.MODEL) if set_folder else PLACEHOLDER + '  (placeholder)'}")


if __name__ == "__main__":
    main()
