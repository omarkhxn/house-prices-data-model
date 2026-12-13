-- FACT: one row per registered sale (transaction). This is the grain.
-- Rules, each one counted in checks/build_summary.json:
--   1. standard sales only: ppd_category_type = 'A' (B = repossessions, bulk and non-market transfers)
--   2. price at least {{MIN_PRICE}} pounds (a handful of 1 pound or nominal transfers are not market sales)
--   3. record_status = 'A' (a new sale; C = change, D = deleted)
--   4. the district must map to an ONS district in the region
create or replace table fact_sales as
select
    s.transaction_id,
    cast(strftime(s.sale_date, '%Y%m%d') as integer) as date_key,
    l.location_key,
    pt.property_type_key,
    t.tenure_key,
    nb.new_build_key,
    s.price
from stg_ppd s
join stg_district_map m on m.ppd_district_key = s.district_key
join dim_location     l  on l.lad_code = m.lad_code
join dim_property_type pt on pt.property_type_code = s.property_type
join dim_tenure       t  on t.tenure_code = s.duration
join dim_new_build    nb on nb.new_build_code = s.old_new
where s.ppd_category_type = 'A'
  and s.price >= {{MIN_PRICE}}
  and s.record_status = 'A';
