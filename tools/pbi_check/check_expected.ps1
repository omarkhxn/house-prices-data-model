# Checks the DAX measures in the open Power BI Desktop file against checks/EXPECTED_NUMBERS.md.
#
# How to use (Windows PowerShell):
#   1. Open powerbi/P2_Land_Registry.pbip in Power BI Desktop and click Refresh (or run this with -Refresh).
#   2. powershell -ExecutionPolicy Bypass -File tools\pbi_check\check_expected.ps1 -Refresh
#
# It finds the Analysis Services engine that Power BI Desktop runs on this PC, sends one DAX query per test, and prints
# PASS or FAIL for each of the 38 expected values. It downloads Microsoft's ADOMD.NET client from NuGet the first time.
param([switch]$Refresh)
$ErrorActionPreference = "Stop"

$cache = Join-Path $env:TEMP "p2-adomd"
$dll = Get-ChildItem $cache -Recurse -Filter Microsoft.AnalysisServices.AdomdClient.dll -ErrorAction SilentlyContinue | Where-Object { $_.FullName -match "net4" } | Select-Object -First 1
if (-not $dll) {
  New-Item -ItemType Directory -Force $cache | Out-Null
  [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
  Invoke-WebRequest "https://www.nuget.org/api/v2/package/Microsoft.AnalysisServices.AdomdClient.retail.amd64" -OutFile "$cache\adomd.zip" -UseBasicParsing
  Expand-Archive "$cache\adomd.zip" -DestinationPath "$cache\x" -Force
  $dll = Get-ChildItem $cache -Recurse -Filter Microsoft.AnalysisServices.AdomdClient.dll | Where-Object { $_.FullName -match "net4" } | Select-Object -First 1
}
Add-Type -Path $dll.FullName

$roots = @("$env:USERPROFILE\Microsoft\Power BI Desktop Store App\AnalysisServicesWorkspaces", "$env:LOCALAPPDATA\Microsoft\Power BI Desktop\AnalysisServicesWorkspaces")
$pf = $roots | Where-Object { Test-Path $_ } | ForEach-Object { Get-ChildItem $_ -Recurse -Filter msmdsrv.port.txt -ErrorAction SilentlyContinue } | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $pf) { throw "Power BI Desktop is not running with a file open." }
$port = ([IO.File]::ReadAllText($pf.FullName, [Text.Encoding]::Unicode)).Trim()
$conn = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$port")
$conn.Open()
$cat = $conn.GetSchemaDataSet("DBSCHEMA_CATALOGS", $null).Tables[0].Rows[0]["CATALOG_NAME"]
$conn.ChangeDatabase($cat)

if ($Refresh) {
  $cmd = $conn.CreateCommand()
  $cmd.CommandText = '{"refresh":{"type":"full","objects":[{"database":"' + $cat + '"}]}}'
  [void]$cmd.ExecuteNonQuery()
  "Refreshed the model from the CSV files."
}

function One($filters, $measure) {
  $cmd = $conn.CreateCommand()
  if ($filters) { $cmd.CommandText = "EVALUATE SUMMARIZECOLUMNS($filters, ""v"", [$measure])" } else { $cmd.CommandText = "EVALUATE ROW(""v"", [$measure])" }
  $r = $cmd.ExecuteReader(); $v = $null
  if ($r.Read()) { $v = $r.GetValue(0); if ($v -is [DBNull]) { $v = $null } }
  $r.Close(); return $v
}

$Y = { param($y) "TREATAS({$y}, dim_date[year])" }
$D = 'TREATAS({"Preston"}, dim_location[district_name])'
$T = { param($t) "TREATAS({""$t""}, dim_property_type[property_type_name])" }
# test, filters, measure, expected (number, or $null for blank), kind: n = whole number, p = percent to 1 decimal
$tests = @(
  @("1", "", "Sales Count", 303284, "n"), @("1", "", "Total Sales Value", 76277327652, "n"), @("1", "", "Average Price", 251505, "n"),
  @("1", "", "Median Price", 211500, "n"), @("1", "", "Price Growth Full Period %", 5.3, "p"),
  @("2", (& $Y 2023), "Median Price", 210000, "n"), @("2", (& $Y 2023), "Median Price PY", 208995, "n"),
  @("2", (& $Y 2023), "Median Price YoY %", 0.5, "p"), @("2", (& $Y 2023), "Sales Count YoY %", -20.1, "p"),
  @("2", (& $Y 2024), "Median Price", 220000, "n"), @("2", (& $Y 2024), "Median Price PY", 210000, "n"),
  @("2", (& $Y 2024), "Median Price YoY %", 4.8, "p"), @("2", (& $Y 2024), "Sales Count YoY %", 6.6, "p"),
  @("3", "", "Median Price YoY %", $null, "p"), @("3", "", "Sales Count YoY %", $null, "p"), @("3", "", "Median Price PY", $null, "n"),
  @("3", (& $Y 2022), "Median Price YoY %", $null, "p"), @("3", (& $Y 2022), "Median Price PY", $null, "n"),
  @("4", (& $Y 2024), "Price Growth Full Period %", 5.3, "p"),
  @("5", $D, "Median Price", 195000, "n"), @("5", $D, "Price Growth Full Period %", 16.0, "p"),
  @("5", $D, "Median Price vs Region %", -7.8, "p"), @("5", $D, "Price Growth Fixed Mix %", 7.7, "p"),
  @("6", "", "Price Growth Fixed Mix %", 3.6, "p"), @("6", ((& $Y 2024) + ", " + $D), "Price Growth Fixed Mix %", 7.7, "p"),
  @("7", ((& $Y 2024) + ", " + (& $T "Detached")), "Sales Count", 21797, "n"), @("7", ((& $Y 2024) + ", " + (& $T "Detached")), "Median Price", 360000, "n"),
  @("7", "ALLTYPES:Detached", "Share of Sales %", 22.4, "p"),
  @("7", ((& $Y 2024) + ", " + (& $T "Semi-detached")), "Sales Count", 34792, "n"), @("7", ((& $Y 2024) + ", " + (& $T "Semi-detached")), "Median Price", 226000, "n"),
  @("7", "ALLTYPES:Semi-detached", "Share of Sales %", 35.7, "p"),
  @("7", ((& $Y 2024) + ", " + (& $T "Terraced")), "Sales Count", 29351, "n"), @("7", ((& $Y 2024) + ", " + (& $T "Terraced")), "Median Price", 157000, "n"),
  @("7", "ALLTYPES:Terraced", "Share of Sales %", 30.1, "p"),
  @("7", ((& $Y 2024) + ", " + (& $T "Flat/maisonette")), "Sales Count", 11556, "n"), @("7", ((& $Y 2024) + ", " + (& $T "Flat/maisonette")), "Median Price", 150000, "n"),
  @("7", "ALLTYPES:Flat/maisonette", "Share of Sales %", 11.9, "p"),
  @("8", ((& $Y 2024) + ", " + (& $T "Terraced")), "Share of Sales %", 100.0, "p")
)

function ShareRow($type) {
  # Test 7: a table with property type on the rows and no property type slicer, so ALLSELECTED sees all four types.
  $cmd = $conn.CreateCommand()
  $cmd.CommandText = "EVALUATE SUMMARIZECOLUMNS(dim_property_type[property_type_name], TREATAS({2024}, dim_date[year]), ""v"", [Share of Sales %])"
  $r = $cmd.ExecuteReader(); $v = $null
  while ($r.Read()) { if ($r.GetValue(0) -eq $type) { $v = $r.GetValue(1) } }
  $r.Close(); return $v
}

$pass = 0; $fail = 0
foreach ($t in $tests) {
  $test, $filters, $measure, $want, $kind = $t
  if ($filters -like "ALLTYPES:*") { $got = ShareRow ($filters.Substring(9)) } else { $got = One $filters $measure }
  if ($null -eq $want) { $ok = ($null -eq $got); $shown = if ($null -eq $got) { "(blank)" } else { "$got" } }
  elseif ($null -eq $got) { $ok = $false; $shown = "(blank)" }
  elseif ($kind -eq "p") { $r = [Math]::Round([double]$got * 100, 1, [MidpointRounding]::AwayFromZero); $ok = ($r -eq $want); $shown = "$r%" }
  else { $r = [Math]::Round([double]$got, 0, [MidpointRounding]::AwayFromZero); $ok = ($r -eq $want); $shown = "$r" }
  $wantShown = if ($null -eq $want) { "(blank)" } elseif ($kind -eq "p") { "$want%" } else { "$want" }
  if ($ok) { $pass++; $s = "PASS" } else { $fail++; $s = "FAIL" }
  "{0}  test {1}  {2,-28} expected {3,-14} got {4}" -f $s, $test, $measure, $wantShown, $shown
}
$conn.Close()
""
"$pass of $($tests.Count) expected values match. $fail failed."
if ($fail -gt 0) { exit 1 }
