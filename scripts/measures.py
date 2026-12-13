"""The DAX measures, defined once. build_pbip.py writes them into the Power BI model and into the docs,
so MODEL.md, DASHBOARD_GUIDE.md and the .tmdl files can never disagree."""

# name, format string, folder, DAX, plain-English meaning, why it exists
MEASURES = [
    dict(name="Sales Count", fmt="#,0", folder="1 Volume",
         dax="COUNTROWS ( fact_sales )",
         meaning="How many sales are in the current filter. Each row of the fact table is one sale, so counting rows counts sales.",
         why="The base number. Without it a median or an average has no context (a median of 12 sales is weak evidence)."),
    dict(name="Total Sales Value", fmt="\\£#,0", folder="1 Volume",
         dax="SUM ( fact_sales[price] )",
         meaning="All the money paid in the sales in the current filter.",
         why="Shows market size. It is the numerator of Average Price, so building it once means one definition of 'value'."),
    dict(name="Average Price", fmt="\\£#,0", folder="2 Price",
         dax="DIVIDE ( [Total Sales Value], [Sales Count] )",
         meaning="Total value divided by number of sales (the mean).",
         why="The number most people expect, kept next to the median to show the gap. Big sales pull the mean up. DIVIDE avoids a divide-by-zero error."),
    dict(name="Median Price", fmt="\\£#,0", folder="2 Price",
         dax="MEDIAN ( fact_sales[price] )",
         meaning="The middle price: half of the sales were cheaper and half dearer.",
         why="The headline price measure. House prices are skewed by a few very expensive sales, so the median is the fair 'typical' price. The ONS house price statistics for small areas (HPSSA) also report the median, which is why I can check my numbers against them (checks/ons_reconciliation.md). The UK House Price Index uses a different average, a geometric mean of hedonic-regression predicted prices, so it is not directly comparable."),
    dict(name="Median Price PY", fmt="\\£#,0", folder="3 Change over time",
         dax=("IF (\n"
              "    HASONEVALUE ( dim_date[year] ),\n"
              "    CALCULATE ( [Median Price], SAMEPERIODLASTYEAR ( dim_date[date] ) )\n"
              ")"),
         meaning="The median price for the same dates one year earlier. Shows only when one year is in context.",
         why="Helper for the year-on-year change. CALCULATE changes the filter on dates, SAMEPERIODLASTYEAR shifts it back 12 months. HASONEVALUE is the same guard as in the YoY measure: with several years selected the shifted dates would overlap the selection and show a misleading number, so it stays blank. Also blank for the first year because there is no earlier data."),
    dict(name="Median Price YoY %", fmt="0.0%;-0.0%;0.0%", folder="3 Change over time",
         dax=("IF (\n"
              "    HASONEVALUE ( dim_date[year] ),\n"
              "    DIVIDE ( [Median Price] - [Median Price PY], [Median Price PY] )\n"
              ")"),
         meaning="Percentage change of the median price compared with the same period last year. Shows only when one year is in context (a year slicer, or a month on a chart axis).",
         why="Answers 'is it going up?'. HASONEVALUE is a guard: with all three years selected, 'same period last year' is not a meaningful comparison, so the measure stays blank instead of showing a wrong number. DIVIDE also returns blank, not an error, for the first year."),
    dict(name="Sales Count YoY %", fmt="0.0%;-0.0%;0.0%", folder="3 Change over time",
         dax=("VAR SalesPY =\n"
              "    CALCULATE ( [Sales Count], SAMEPERIODLASTYEAR ( dim_date[date] ) )\n"
              "RETURN\n"
              "    IF ( HASONEVALUE ( dim_date[year] ), DIVIDE ( [Sales Count] - SalesPY, SalesPY ) )"),
         meaning="Percentage change in the number of sales compared with the same period last year. Same one-year guard as Median Price YoY %.",
         why="Prices and volumes can tell different stories. In this data volumes fell sharply in 2023 while prices held. A variable (VAR) holds the last-year count so it is calculated once."),
    dict(name="Price Growth Full Period %", fmt="0.0%;-0.0%;0.0%", folder="3 Change over time",
         dax=("VAR FirstYear =\n"
              "    CALCULATE ( MIN ( dim_date[year] ), REMOVEFILTERS ( dim_date ) )\n"
              "VAR LastYear =\n"
              "    CALCULATE ( MAX ( dim_date[year] ), REMOVEFILTERS ( dim_date ) )\n"
              "VAR PriceFirst =\n"
              "    CALCULATE ( [Median Price], REMOVEFILTERS ( dim_date ), dim_date[year] = FirstYear )\n"
              "VAR PriceLast =\n"
              "    CALCULATE ( [Median Price], REMOVEFILTERS ( dim_date ), dim_date[year] = LastYear )\n"
              "RETURN\n"
              "    DIVIDE ( PriceLast - PriceFirst, PriceFirst )"),
         meaning="Change in the median price from the first year in the data to the last year, for whatever district or property type is selected.",
         why="This is the measure behind the business question (where are prices rising fastest). REMOVEFILTERS on dates makes it ignore the year slicer, so every district is compared over the same full period."),
    dict(name="Price Growth Fixed Mix %", fmt="0.0%;-0.0%;0.0%", folder="3 Change over time",
         dax=("VAR FirstYear =\n"
              "    CALCULATE ( MIN ( dim_date[year] ), REMOVEFILTERS ( dim_date ) )\n"
              "VAR LastYear =\n"
              "    CALCULATE ( MAX ( dim_date[year] ), REMOVEFILTERS ( dim_date ) )\n"
              "VAR MedianFirst =\n"
              "    CALCULATE ( [Median Price], REMOVEFILTERS ( dim_date ), dim_date[year] = FirstYear )\n"
              "VAR TypeCounts =\n"
              "    ADDCOLUMNS (\n"
              "        VALUES ( dim_property_type[property_type_key] ),\n"
              "        \"@First\", CALCULATE ( COUNTROWS ( fact_sales ), REMOVEFILTERS ( dim_date ), dim_date[year] = FirstYear ),\n"
              "        \"@Last\", CALCULATE ( COUNTROWS ( fact_sales ), REMOVEFILTERS ( dim_date ), dim_date[year] = LastYear )\n"
              "    )\n"
              "VAR TypesInBoth =\n"
              "    FILTER ( TypeCounts, [@First] > 0 && [@Last] > 0 )\n"
              "VAR TotalFirst = SUMX ( TypesInBoth, [@First] )\n"
              "VAR TotalLast = SUMX ( TypesInBoth, [@Last] )\n"
              "VAR Weighted =\n"
              "    CALCULATETABLE (\n"
              "        ADDCOLUMNS (\n"
              "            SUMMARIZE ( fact_sales, dim_property_type[property_type_key], fact_sales[price] ),\n"
              "            \"@Weight\",\n"
              "                VAR TypeKey = dim_property_type[property_type_key]\n"
              "                VAR TypeFirst = SUMX ( FILTER ( TypesInBoth, dim_property_type[property_type_key] = TypeKey ), [@First] )\n"
              "                VAR TypeLast = SUMX ( FILTER ( TypesInBoth, dim_property_type[property_type_key] = TypeKey ), [@Last] )\n"
              "                RETURN\n"
              "                    IF (\n"
              "                        TypeLast > 0,\n"
              "                        CALCULATE ( COUNTROWS ( fact_sales ) ) * DIVIDE ( TypeFirst / TotalFirst, TypeLast / TotalLast ),\n"
              "                        0\n"
              "                    )\n"
              "        ),\n"
              "        REMOVEFILTERS ( dim_date ),\n"
              "        dim_date[year] = LastYear\n"
              "    )\n"
              "VAR Cumulative =\n"
              "    ADDCOLUMNS (\n"
              "        Weighted,\n"
              "        \"@Cum\",\n"
              "            VAR P = fact_sales[price]\n"
              "            RETURN SUMX ( FILTER ( Weighted, fact_sales[price] <= P ), [@Weight] )\n"
              "    )\n"
              "VAR TotalWeight = SUMX ( Weighted, [@Weight] )\n"
              "VAR Slack = TotalWeight * 0.000000001\n"
              "VAR LowerMedian =\n"
              "    MINX ( FILTER ( Cumulative, [@Cum] >= TotalWeight / 2 - Slack ), fact_sales[price] )\n"
              "VAR UpperMedian =\n"
              "    MINX ( FILTER ( Cumulative, [@Cum] > TotalWeight / 2 + Slack ), fact_sales[price] )\n"
              "RETURN\n"
              "    IF ( TotalWeight > 0, DIVIDE ( ( LowerMedian + UpperMedian ) / 2, MedianFirst ) - 1 )"),
         meaning="Change in the median price from the first year to the last year if the mix of property types had stayed the same as in the first year. It reweights the last year's sales so each type has the share it had in the first year, then takes the median of those reweighted prices and compares it with the first year's median.",
         why="This is the answer to the business question. The plain growth measure can rise just because a district sold more detached homes and fewer flats. Both numbers here are medians, so this one can be set next to Price Growth Full Period % and compared. It uses a weighted median: sort the last year's sales by price, give each sale the weight (type share in the first year) divided by (type share in the last year), and take the price where the running weight reaches half. The two middle prices are averaged, as MEDIAN does, so with equal weights it equals MEDIAN. It is heavy for DAX (it loops over every distinct price), so I use it only in the district bar chart and table. The SQL version in sql/10_findings.sql gives the numbers to expect (checks/EXPECTED_NUMBERS.md). Not yet run in Power BI Desktop."),
    dict(name="Share of Sales %", fmt="0.0%;-0.0%;0.0%", folder="4 Comparison",
         dax="DIVIDE ( [Sales Count], CALCULATE ( [Sales Count], ALLSELECTED ( dim_property_type ) ) )",
         meaning="Each property type's share of all the sales currently selected.",
         why="Shows the mix of the market. ALLSELECTED keeps the slicers the user chose but removes the filter from the visual's own rows, so the shares add up to 100% across the rows of a visual. Because it keeps the user's slicers, it shows 100% for a type that is the only one selected in a Property type slicer: that is correct, not a bug."),
    dict(name="Median Price vs Region %", fmt="0.0%;-0.0%;0.0%", folder="4 Comparison",
         dax="DIVIDE ( [Median Price], CALCULATE ( [Median Price], REMOVEFILTERS ( dim_location ) ) ) - 1",
         meaning="How far a district's median price sits above (positive) or below (negative) the median for the whole region, in the same period and property type.",
         why="Gives a district a yardstick. REMOVEFILTERS on dim_location lets one visual row show both its own value and the region value."),
]
