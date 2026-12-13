# Where are house prices rising fastest in the North West?

**Question.** Between 2022 and 2024, which districts of the North West saw the biggest rise in typical house prices, once the mix of homes sold is held fixed?

**Who this is for.** I wrote it for the regional manager of an estate agency chain in the North West (an imagined reader for this project) who must decide which three districts get an extra valuer next year.

**Data.** HM Land Registry Price Paid Data, 303,284 standard sales in 35 districts, joined to the ONS district to region lookup. Prices are what buyers paid, not asking prices. Details and licence: `data/SOURCES.md`. 33 of 33 data-quality checks pass (`checks/quality_report.md`). My medians match the ONS published medians for all 35 districts in both years (see the check against ONS below).

## Findings

1. **The region rose 5.3% but the market got quieter.** The median price went from £208,995 in 2022 to £220,000 in 2024. The number of sales fell from 114,370 to 97,496 (down 14.8%). A 95% range for the price rise is 4.8% to 6.3%. At the 2022 mix of home types the region rose 3.6%.
2. **The headline leader, Preston, drops from first to number 4 once the mix is held fixed, and about half of its rise is a change in what was sold.** Its median went from £181,000 to £210,000 (+16.0%). Detached homes rose from 31.2% to 34.9% of its sales and flats fell from 10.9% to 7.4%. If I reweight the 2024 sales to the 2022 mix of types and compare medians with medians, Preston rises +7.7%: 8.3 of the 16.0 points (52%) came from the mix. The fixed-mix leaders are West Lancashire +9.1% (95% range +4.5% to +11.6%); Rossendale +8.8% (95% range +3.8% to +14.3%); Blackburn with Darwen +8.0% (95% range +5.2% to +12.6%); Preston +7.7% (95% range +2.7% to +11.1%); Chorley +7.5% (95% range +2.4% to +10.3%). The ranges overlap, so I would not separate the five places on this evidence alone. 2 districts fell on the headline measure: Ribble Valley (-0.3%), Salford (-1.7%).
3. **Preston is a new-build market, but new builds do not explain its rise.** 27.0% of its 2022 sales were new builds, against 11.6% for the region, and 426 of its 829 detached sales in 2022 were new builds (their median £264,995 against £159,475 for existing homes). The new-build share fell to 23.7% by 2024, so it did not push the 2024 median up. Looking at existing homes only, Preston rose +11.6%.
4. **Terraced homes rose most; flats rose least.** Region-wide: terraced +5.0%, semi-detached +4.1%, detached +2.9%, flat/maisonette +1.4%.

## Check against ONS

The Office for National Statistics publishes median prices and sale counts for each district, built from the same Land Registry file. In the latest edition (year ending March 2026, published 17 September 2026) my median is within 0.56% of ONS for every district in 2022 and within 1.02% in 2024 (mean gap 0.03% and 0.14%), and my count of sales is within 3.0%. The tolerance I set is 2% for the median and 5% for the count (I set it after seeing the gaps, so it guards against regressions rather than proving anything), and checks O01 and O02 enforce it. An older ONS edition (September 2023) disagreed more: 3.3% on average and +13.1% in Preston, because it counted 4,353 new-build sales in 2022 where my file has 12,458. I think the older file simply held fewer of the late-registered sales, but I cannot test that. The 35-district table with a reason for each gap is in `checks/ons_reconciliation.md`.

## Recommendation

For the regional manager: rank districts on the fixed-mix growth, not the headline median, and put the extra valuers where the rise holds up once the mix is fixed. Start with the top three on that measure, West Lancashire (+9.1%), Rossendale (+8.8%) and Blackburn with Darwen (+8.0%), and treat Preston as rising +7.7%, not +16.0%. 7 districts are in the top 10 on both measures (West Lancashire, Blackburn with Darwen, Preston, Chorley, Rochdale, Bolton, St. Helens), so they are the safest picks. Because the five leaders are close, check the type of home before acting: the strongest type differs by district.

## Limits

- Three years only, and prices are not adjusted for inflation.
- A median ignores home size, bedrooms and condition. Holding the mix of four property types fixed is a rough control, not a full price index.
- Non-standard sales (category B, such as repossessions) and 11 sales under £10,000 are left out.
- The 95% ranges come from resampling the sales 1000 times. For Preston the 2022 to 2024 rise is 9.3% to 20.0% on the headline measure and 2.7% to 11.1% at fixed mix. They are not forecasts.
