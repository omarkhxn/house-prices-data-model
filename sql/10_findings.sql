-- FINDINGS: every number in REPORT.md comes from these queries, run on the exported model CSVs.
-- Each block starts with "-- name: <id>". The same logic is what the DAX measures in MODEL.md compute.

-- name: region_by_year
select d.year,
       count(*)                                  as sales_count,
       sum(f.price)                              as total_value,
       round(avg(f.price))                       as average_price,
       median(f.price)                           as median_price
from fact_sales f join dim_date d using (date_key)
group by d.year order by d.year;

-- name: type_by_year
select p.property_type_name, d.year, count(*) as sales_count, median(f.price) as median_price
from fact_sales f join dim_date d using (date_key) join dim_property_type p using (property_type_key)
group by all order by p.property_type_name, d.year;

-- name: district_growth
-- Median price per district in the first and last year, and the percentage change.
with y as (
    select l.district_name, d.year, count(*) as sales_count, median(f.price) as median_price
    from fact_sales f join dim_date d using (date_key) join dim_location l using (location_key)
    group by all)
select a.district_name,
       a.sales_count as sales_first, b.sales_count as sales_last,
       a.median_price as median_first, b.median_price as median_last,
       round(100 * (b.median_price / a.median_price - 1), 1) as growth_pct
from y a join y b on a.district_name = b.district_name
where a.year = (select min(year) from dim_date) and b.year = (select max(year) from dim_date)
order by growth_pct desc, a.district_name;

-- name: district_growth_fixed_mix
-- Same question, but holding the mix of property types fixed at the first-year mix.
-- Method: take the last-year sales, give every sale the weight
--     (type share of first-year sales) / (type share of last-year sales),
-- so the last-year sales look like a first-year mix of Detached, Semi-detached, Terraced and Flat.
-- The answer is the WEIGHTED MEDIAN of those last-year prices, compared with the actual first-year median.
-- Both numbers are medians, so the result is comparable with the headline growth (district_growth).
-- Weighted median = average of the lower median (first price where the running weight reaches 50%)
-- and the upper median (first price where it passes 50%). With equal weights it equals an ordinary median.
-- A type counts only if the district sold it in both years (its share is then re-scaled to 100%).
-- area_type = 'region' is one extra row: the whole region at its own first-year mix.
with yrs as (select min(year) as y0, max(year) as y1 from dim_date),
base as (
    select l.district_name, p.property_type_key as ptype, d.year, f.price
    from fact_sales f join dim_date d using (date_key) join dim_location l using (location_key)
         join dim_property_type p using (property_type_key), yrs
    where d.year in (y0, y1)),
s as (
    select 'district' as area_type, district_name as area, ptype, year, price from base
    union all
    select 'region', '{{REGION}} (all districts)', ptype, year, price from base),
cnt as (
    select area_type, area, ptype,
           count(*) filter (where year = (select y0 from yrs)) as n0,
           count(*) filter (where year = (select y1 from yrs)) as n1
    from s group by all),
cnt2 as (select *, sum(n0) over (partition by area_type, area) as all0 from cnt),
sh as (
    select area_type, area, ptype, n0, n1, all0,
           n0 * 1.0 / sum(n0) over (partition by area_type, area) as sh0,
           n1 * 1.0 / sum(n1) over (partition by area_type, area) as sh1
    from cnt2 where n0 > 0 and n1 > 0),
w as (
    select s.area_type, s.area, s.price, sh.sh0 / sh.sh1 as wt
    from s join sh using (area_type, area, ptype), yrs
    where s.year = y1),
cum as (
    select area_type, area, price,
           sum(wt) over (partition by area_type, area order by price) / sum(wt) over (partition by area_type, area) as cw
    from w),
fixed as (
    select area_type, area,
           (min(price) filter (where cw >= 0.5 - 1e-9) + min(price) filter (where cw > 0.5 + 1e-9)) / 2.0 as median_last_fixed_mix
    from cum group by all),
first_med as (
    select area_type, area, median(price) as median_first, count(*) as sales_first
    from s, yrs where year = y0 group by all),
covered as (select area_type, area, sum(n0) * 1.0 / max(all0) as cov from sh group by all)
select fixed.area_type, fixed.area as district_name,
       first_med.median_first, fixed.median_last_fixed_mix,
       round(100 * (fixed.median_last_fixed_mix / first_med.median_first - 1), 1) as fixed_mix_growth_pct,
       round(100 * covered.cov, 1) as first_year_sales_covered_pct
from fixed join first_med using (area_type, area) join covered using (area_type, area)
order by fixed.area_type desc, fixed_mix_growth_pct desc, district_name;

-- name: type_growth
with y as (
    select p.property_type_name, d.year, count(*) as n, median(f.price) as m
    from fact_sales f join dim_date d using (date_key) join dim_property_type p using (property_type_key)
    group by all)
select a.property_type_name, a.m as median_first, b.m as median_last,
       round(100 * (b.m / a.m - 1), 1) as growth_pct, a.n as sales_first, b.n as sales_last
from y a join y b on a.property_type_name = b.property_type_name
where a.year = (select min(year) from dim_date) and b.year = (select max(year) from dim_date)
order by growth_pct desc, a.property_type_name;

-- name: new_build_by_year
select d.year, nb.new_build_name, count(*) as sales_count, median(f.price) as median_price
from fact_sales f join dim_date d using (date_key) join dim_new_build nb using (new_build_key)
group by all order by d.year, nb.new_build_name;

-- name: yoy_region
select year, median_price,
       round(100 * (median_price / lag(median_price) over (order by year) - 1), 1) as median_yoy_pct,
       sales_count,
       round(100 * (sales_count * 1.0 / lag(sales_count) over (order by year) - 1), 1) as sales_yoy_pct
from (select d.year, median(f.price) as median_price, count(*) as sales_count
      from fact_sales f join dim_date d using (date_key) group by d.year)
order by year;

-- name: district_type_growth
-- District and property type together. Only combinations with at least 100 sales in both years.
with y as (
    select l.district_name, p.property_type_name, d.year, count(*) as n, median(f.price) as m
    from fact_sales f join dim_date d using (date_key) join dim_location l using (location_key)
         join dim_property_type p using (property_type_key)
    group by all)
select a.district_name, a.property_type_name, a.n as sales_first, b.n as sales_last,
       a.m as median_first, b.m as median_last, round(100 * (b.m / a.m - 1), 1) as growth_pct
from y a join y b on a.district_name = b.district_name and a.property_type_name = b.property_type_name
where a.year = (select min(year) from dim_date) and b.year = (select max(year) from dim_date)
  and a.n >= 100 and b.n >= 100
order by growth_pct desc, a.district_name, a.property_type_name;

-- name: mix_top_district
-- What changed in the headline top district? Share of its sales by property type, first and last year.
with yrs as (select min(year) as y0, max(year) as y1 from dim_date),
g as (
    select l.district_name,
           median(case when d.year = y1 then f.price end) / median(case when d.year = y0 then f.price end) as r
    from fact_sales f join dim_date d using (date_key) join dim_location l using (location_key), yrs
    group by l.district_name),
top as (select district_name from g order by r desc, district_name limit 1),
x as (
    select l.district_name, d.year, p.property_type_name, f.price
    from fact_sales f join dim_date d using (date_key) join dim_location l using (location_key)
         join dim_property_type p using (property_type_key), yrs
    where l.district_name in (select district_name from top) and d.year in (y0, y1)),
agg as (
    select district_name, year, property_type_name, count(*) as sales_count, median(price) as median_price
    from x group by district_name, year, property_type_name)
select district_name, year, property_type_name, sales_count,
       round(100.0 * sales_count / sum(sales_count) over (partition by year), 1) as share_pct,
       median_price
from agg order by year, property_type_name;

-- name: top_district_new_build_by_type
-- Same district as above. How many of its sales were new builds, by property type, first and last year.
with yrs as (select min(year) as y0, max(year) as y1 from dim_date),
g as (
    select l.district_name,
           median(case when d.year = y1 then f.price end) / median(case when d.year = y0 then f.price end) as r
    from fact_sales f join dim_date d using (date_key) join dim_location l using (location_key), yrs
    group by l.district_name),
top as (select district_name from g order by r desc, district_name limit 1)
select l.district_name, d.year, p.property_type_name,
       count(*) as sales_count,
       count(*) filter (where nb.new_build_name = 'New build') as new_build_sales,
       round(100.0 * count(*) filter (where nb.new_build_name = 'New build') / count(*), 1) as new_build_pct
from fact_sales f join dim_date d using (date_key) join dim_location l using (location_key)
     join dim_property_type p using (property_type_key) join dim_new_build nb using (new_build_key), yrs
where l.district_name in (select district_name from top) and d.year in (y0, y1)
group by all order by d.year, p.property_type_name;

-- name: top_district_new_build_median
-- Same district. Median price of new builds and of existing homes, first and last year.
with yrs as (select min(year) as y0, max(year) as y1 from dim_date),
g as (
    select l.district_name,
           median(case when d.year = y1 then f.price end) / median(case when d.year = y0 then f.price end) as r
    from fact_sales f join dim_date d using (date_key) join dim_location l using (location_key), yrs
    group by l.district_name),
top as (select district_name from g order by r desc, district_name limit 1),
agg as (
    select l.district_name, d.year, nb.new_build_name, count(*) as sales_count, median(f.price) as median_price
    from fact_sales f join dim_date d using (date_key) join dim_location l using (location_key)
         join dim_new_build nb using (new_build_key), yrs
    where l.district_name in (select district_name from top) and d.year in (y0, y1)
    group by l.district_name, d.year, nb.new_build_name)
select district_name, year, new_build_name, sales_count, median_price,
       round(100.0 * sales_count / sum(sales_count) over (partition by year), 1) as share_pct
from agg order by year, new_build_name;
