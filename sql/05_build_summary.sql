-- Where did every raw row go? One row per reason, adding up to the raw total.
create or replace table build_summary as
select '1 raw rows read'                            as step, count(*) as rows from stg_ppd
union all
select '2 dropped: category B (non-standard sale)', count(*) from stg_ppd where ppd_category_type <> 'A'
union all
select '3 dropped: price under {{MIN_PRICE}}', count(*) from stg_ppd where ppd_category_type = 'A' and price < {{MIN_PRICE}}
union all
select '4 dropped: record status not A', count(*) from stg_ppd
  where ppd_category_type = 'A' and price >= {{MIN_PRICE}} and record_status <> 'A'
union all
select '5 dropped: district not in region map', count(*) from stg_ppd s
  where ppd_category_type = 'A' and price >= {{MIN_PRICE}} and record_status = 'A'
    and s.district_key not in (select ppd_district_key from stg_district_map)
union all
select '6 fact_sales rows', count(*) from fact_sales;
