# Reconciliation with the ONS house price statistics

I compare my median price and my number of sales for each of the 35 districts with the Office for National Statistics (ONS) House Price Statistics for Small Areas, the edition for the year ending March 2026 (published 17 September 2026; data/SOURCES.md has the link). ONS also builds its figures from the HM Land Registry Price Paid Data, so a large gap would mean I filtered or joined wrongly. Both sides cover all dwellings, calendar years 2022 and 2024 (ONS "year ending December").

**Tolerance:** my median within 2% of the ONS median, and my count of sales within 5% of the ONS count, for every district and both years (checks O01 and O02). I set these after seeing the gaps, so they are a guard against regressions, not an independent test.

| Year | Districts | Within median tolerance | Mean absolute median gap | Largest median gap | Within count tolerance | Largest count gap |
|---|---:|---:|---:|---|---:|---:|
| 2022 | 35 | 35 | 0.03% | 0.56% (Preston) | 35 | 1.17% |
| 2024 | 35 | 35 | 0.14% | 1.02% (Cheshire East) | 35 | 3.00% |

## Every district

| District | 2022 mine | 2022 ONS | Gap | 2024 mine | 2024 ONS | Gap | Sales 2022 mine / ONS | Sales 2024 mine / ONS | Reason for any gap |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Blackburn with Darwen | £150,000 | £150,000 | +0.00% | £167,000 | £167,000 | +0.00% | 2,084 / 2,084 | 2,068 / 2,069 | identical both years |
| Blackpool | £135,000 | £135,000 | +0.00% | £135,000 | £135,000 | +0.00% | 2,608 / 2,594 | 2,015 / 2,010 | 2022: I count 14 more sales than ONS (+0.5%); 2024: I count 5 more sales than ONS (+0.2%) |
| Bolton | £180,000 | £180,000 | +0.00% | £200,500 | £200,050 | +0.22% | 4,016 / 4,016 | 3,291 / 3,276 | 2024: I count 15 more sales than ONS (+0.5%); median differs by £450; a median moves when the set of sales differs |
| Burnley | £130,000 | £130,000 | +0.00% | £130,500 | £130,000 | +0.38% | 1,718 / 1,714 | 1,490 / 1,480 | 2022: I count 4 more sales than ONS (+0.2%); 2024: I count 10 more sales than ONS (+0.7%); median differs by £500; a median moves when the set of sales differs |
| Bury | £229,000 | £229,000 | +0.00% | £240,000 | £240,000 | +0.00% | 2,765 / 2,764 | 2,382 / 2,381 | identical both years |
| Cheshire East | £283,000 | £282,748 | +0.09% | £298,000 | £295,000 | +1.02% | 7,983 / 7,976 | 6,781 / 6,746 | 2022: I count 7 more sales than ONS (+0.1%); median differs by £252; a median moves when the set of sales differs; 2024: I count 35 more sales than ONS (+0.5%); median differs by £3,000; a median moves when the set of sales differs |
| Cheshire West and Chester | £250,000 | £250,000 | +0.00% | £260,000 | £260,000 | +0.00% | 6,040 / 6,038 | 5,176 / 5,159 | 2024: I count 17 more sales than ONS (+0.3%) |
| Chorley | £200,000 | £200,000 | +0.00% | £220,000 | £220,000 | +0.00% | 1,938 / 1,938 | 1,649 / 1,601 | 2024: I count 48 more sales than ONS (+3.0%) |
| Cumberland | £165,000 | £165,000 | +0.00% | £175,000 | £175,000 | +0.00% | 5,004 / 5,004 | 4,459 / 4,453 | 2024: I count 6 more sales than ONS (+0.1%) |
| Fylde | £232,500 | £232,250 | +0.11% | £242,000 | £242,000 | +0.00% | 1,853 / 1,854 | 1,452 / 1,449 | 2022: I count 1 fewer sales than ONS (-0.1%); median differs by £250; a median moves when the set of sales differs; 2024: I count 3 more sales than ONS (+0.2%) |
| Halton | £173,000 | £173,000 | +0.00% | £187,500 | £187,500 | +0.00% | 1,588 / 1,581 | 1,492 / 1,487 | 2022: I count 7 more sales than ONS (+0.4%); 2024: I count 5 more sales than ONS (+0.3%) |
| Hyndburn | £130,000 | £130,000 | +0.00% | £132,500 | £132,500 | +0.00% | 1,349 / 1,349 | 1,140 / 1,138 | 2024: I count 2 more sales than ONS (+0.2%) |
| Knowsley | £180,000 | £180,000 | +0.00% | £195,000 | £194,995 | +0.00% | 2,081 / 2,087 | 1,896 / 1,869 | 2022: I count 6 fewer sales than ONS (-0.3%); 2024: I count 27 more sales than ONS (+1.4%) |
| Lancaster | £186,000 | £186,000 | +0.00% | £199,000 | £199,000 | +0.00% | 2,308 / 2,304 | 1,925 / 1,924 | 2022: I count 4 more sales than ONS (+0.2%); 2024: I count 1 more sales than ONS (+0.1%) |
| Liverpool | £160,000 | £160,000 | +0.00% | £170,000 | £170,000 | +0.00% | 5,746 / 5,718 | 4,836 / 4,821 | 2022: I count 28 more sales than ONS (+0.5%); 2024: I count 15 more sales than ONS (+0.3%) |
| Manchester | £243,318 | £243,262 | +0.02% | £255,000 | £255,000 | +0.00% | 6,043 / 6,031 | 4,998 / 4,990 | 2022: I count 12 more sales than ONS (+0.2%); 2024: I count 8 more sales than ONS (+0.2%) |
| Oldham | £185,000 | £185,000 | +0.00% | £200,000 | £200,000 | +0.00% | 2,747 / 2,748 | 2,332 / 2,323 | 2024: I count 9 more sales than ONS (+0.4%) |
| Pendle | £135,975 | £135,950 | +0.02% | £139,950 | £139,950 | +0.00% | 1,552 / 1,551 | 1,296 / 1,296 | 2022: I count 1 more sales than ONS (+0.1%) |
| Preston | £181,000 | £180,000 | +0.56% | £210,000 | £208,000 | +0.96% | 2,660 / 2,630 | 2,139 / 2,110 | 2022: I count 30 more sales than ONS (+1.1%); median differs by £1,000; a median moves when the set of sales differs; 2024: I count 29 more sales than ONS (+1.4%); median differs by £2,000; a median moves when the set of sales differs |
| Ribble Valley | £266,995 | £266,995 | +0.00% | £266,250 | £266,000 | +0.09% | 1,248 / 1,249 | 1,086 / 1,085 | 2022: I count 1 fewer sales than ONS (-0.1%); 2024: I count 1 more sales than ONS (+0.1%); median differs by £250; a median moves when the set of sales differs |
| Rochdale | £185,000 | £185,000 | +0.00% | £205,000 | £205,000 | +0.00% | 2,981 / 2,979 | 2,441 / 2,419 | 2022: I count 2 more sales than ONS (+0.1%); 2024: I count 22 more sales than ONS (+0.9%) |
| Rossendale | £174,575 | £174,150 | +0.24% | £184,995 | £184,972 | +0.01% | 1,212 / 1,207 | 1,023 / 1,022 | 2022: I count 5 more sales than ONS (+0.4%); median differs by £425; a median moves when the set of sales differs; 2024: I count 1 more sales than ONS (+0.1%) |
| Salford | £229,000 | £229,000 | +0.00% | £225,000 | £225,000 | +0.00% | 4,071 / 4,070 | 3,448 / 3,434 | 2024: I count 14 more sales than ONS (+0.4%) |
| Sefton | £212,000 | £212,000 | +0.00% | £225,000 | £224,748 | +0.11% | 4,315 / 4,324 | 3,857 / 3,834 | 2022: I count 9 fewer sales than ONS (-0.2%); 2024: I count 23 more sales than ONS (+0.6%); median differs by £252; a median moves when the set of sales differs |
| South Ribble | £209,995 | £209,995 | +0.00% | £210,000 | £210,000 | +0.00% | 2,297 / 2,305 | 1,838 / 1,842 | 2022: I count 8 fewer sales than ONS (-0.3%); 2024: I count 4 fewer sales than ONS (-0.2%) |
| St. Helens | £170,000 | £170,000 | +0.00% | £185,000 | £185,000 | +0.00% | 2,642 / 2,643 | 2,255 / 2,250 | 2024: I count 5 more sales than ONS (+0.2%) |
| Stockport | £290,000 | £290,000 | +0.00% | £296,000 | £296,000 | +0.00% | 4,656 / 4,656 | 4,238 / 4,226 | 2024: I count 12 more sales than ONS (+0.3%) |
| Tameside | £198,250 | £198,250 | +0.00% | £212,000 | £212,000 | +0.00% | 3,240 / 3,240 | 2,799 / 2,798 | identical both years |
| Trafford | £340,000 | £340,000 | +0.00% | £356,000 | £357,000 | -0.28% | 3,344 / 3,346 | 3,113 / 3,089 | 2022: I count 2 fewer sales than ONS (-0.1%); 2024: I count 24 more sales than ONS (+0.8%); median differs by £1,000; a median moves when the set of sales differs |
| Warrington | £250,000 | £250,175 | -0.07% | £250,000 | £250,000 | +0.00% | 3,349 / 3,346 | 2,675 / 2,673 | 2022: I count 3 more sales than ONS (+0.1%); median differs by £175; a median moves when the set of sales differs; 2024: I count 2 more sales than ONS (+0.1%) |
| West Lancashire | £220,000 | £220,000 | +0.00% | £242,250 | £240,000 | +0.94% | 1,778 / 1,778 | 1,637 / 1,621 | 2024: I count 16 more sales than ONS (+1.0%); median differs by £2,250; a median moves when the set of sales differs |
| Westmorland and Furness | £240,000 | £240,000 | +0.00% | £242,161 | £240,000 | +0.90% | 4,291 / 4,285 | 3,552 / 3,542 | 2022: I count 6 more sales than ONS (+0.1%); 2024: I count 10 more sales than ONS (+0.3%); median differs by £2,161; a median moves when the set of sales differs |
| Wigan | £185,000 | £185,000 | +0.00% | £190,000 | £190,000 | +0.00% | 5,432 / 5,433 | 4,472 / 4,465 | 2024: I count 7 more sales than ONS (+0.2%) |
| Wirral | £200,000 | £200,000 | +0.00% | £213,500 | £213,500 | +0.00% | 5,152 / 5,151 | 4,316 / 4,314 | identical both years |
| Wyre | £194,950 | £195,000 | -0.03% | £197,000 | £197,000 | +0.00% | 2,279 / 2,306 | 1,929 / 1,931 | 2022: I count 27 fewer sales than ONS (-1.2%); 2024: I count 2 fewer sales than ONS (-0.1%) |

## Why the older ONS edition disagreed more

The first ONS file I found was the 20 September 2023 edition (HPSSA datasets 6 to 9), which only reaches the year ending March 2023 and still uses the six old Cumbria districts. Against it, for 2022, my medians for its 39 areas differ by 3.3% on average, and by +13.1% in Preston. The sale counts show where it comes from: that edition counted 4,353 new-build sales in 2022 where my file, downloaded in December 2026, has 12,458, and 93,798 existing-home sales where I have 100,025. My best explanation is the data cut-off: ONS built that edition from the Price Paid file as it stood in 2023, and sales are added to the file after their sale date, so it held fewer 2022 sales than the file I downloaded in December 2026. I cannot test this, because the file has no registration date. The newer ONS edition (built in 2026 from a later file) agrees with me closely, which supports it. ONS also says (quality note, section on output quality) that Price Paid records it cannot match to a postcode are left out; it says these are infrequent.
