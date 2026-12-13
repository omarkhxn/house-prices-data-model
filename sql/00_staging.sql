-- STAGING: read the raw files and clean the types. No business rules yet.
-- {{...}} tokens are filled in by scripts/build_model.py.

-- Land Registry sales. The transaction id comes wrapped in { } so we strip them.
create or replace table stg_ppd as
select
    replace(replace(transaction_id, '{', ''), '}', '')            as transaction_id,
    price,
    cast(date_of_transfer as date)                                as sale_date,
    property_type,
    old_new,
    duration,
    -- A match key: upper case, letters and spaces only, so "ST HELENS" matches ONS "St. Helens".
    upper(regexp_replace(trim(district), '[^A-Za-z ]', '', 'g'))  as district_key,
    ppd_category_type,
    record_status
from read_csv('{{PPD_FILE}}', header = true,
              types = {'price': 'BIGINT', 'date_of_transfer': 'DATE'});

-- ONS lookup: local authority district (LAD) -> region.
create or replace table stg_lad as
select
    LAD25CD as lad_code,
    LAD25NM as lad_name,
    RGN25CD as region_code,
    RGN25NM as region_name,
    upper(regexp_replace(LAD25NM, '[^A-Za-z ]', '', 'g')) as district_key
from read_csv('{{ONS_FILE}}', header = true);

-- Old district names that no longer exist (Cumbria, April 2023) mapped to the new ONS district.
create or replace table stg_alias as
select
    upper(regexp_replace(ppd_district, '[^A-Za-z ]', '', 'g')) as district_key,
    ons_lad_name
from read_csv('{{ALIAS_FILE}}', header = true);

-- One row per Land Registry district name -> one ONS district. Direct name match, or the alias.
create or replace table stg_district_map as
select l.district_key as ppd_district_key, l.lad_code from stg_lad l
union all
select a.district_key, l.lad_code from stg_alias a join stg_lad l on l.lad_name = a.ons_lad_name;
