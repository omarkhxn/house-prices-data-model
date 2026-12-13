-- DIMENSION: location. One row per ONS local authority district in the chosen region.
-- Natural key = ONS code (E08000003). Surrogate key = small whole number, used by the fact table.
create or replace table dim_location as
select
    row_number() over (order by lad_code)  as location_key,
    lad_code,
    lad_name                               as district_name,
    region_code,
    region_name
from stg_lad
where region_name = '{{REGION}}';
