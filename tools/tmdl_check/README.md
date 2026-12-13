# TMDL check (optional)

Loads `powerbi/P2_Land_Registry.SemanticModel/definition` with Microsoft's own TMDL parser (`TmdlSerializer`, NuGet package `Microsoft.AnalysisServices.NetCore.retail.amd64`, version 19.84.1) and prints every table, measure and relationship it found. It fails with an error if a keyword is unknown, a relationship points at a column that does not exist, or the indentation is wrong.

It does **not** check that the DAX or the Power Query (M) logic is right, and it is not Power BI Desktop.

```
python tools/tmdl_check/selftest.py
```

The self-test parses the real model (it must find 6 tables, as many measures as `scripts/measures.py` defines, and 5 relationships), then parses three deliberately broken copies, which must all be rejected. To parse just once and print the details:

```
dotnet run --project tools/tmdl_check -- powerbi/P2_Land_Registry.SemanticModel/definition
```

Needs the .NET 8 SDK (`dotnet` on the PATH, or set the `DOTNET` environment variable to its full path when running the self-test) and internet the first time, to fetch the NuGet package.
