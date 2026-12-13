-- SMALL DIMENSIONS: descriptions for the one-letter codes Land Registry uses.
-- Only codes that occur in the sales we keep get a row (no unused members).
create or replace table dim_property_type as
select
    row_number() over (order by sort_order) as property_type_key,
    property_type_code,
    property_type_name,
    property_group
from (values
    ('D', 'Detached',      'House', 1),
    ('S', 'Semi-detached', 'House', 2),
    ('T', 'Terraced',      'House', 3),
    ('F', 'Flat/maisonette', 'Flat', 4),
    ('O', 'Other',         'Other', 5)
) as t(property_type_code, property_type_name, property_group, sort_order)
where property_type_code in (select distinct property_type from stg_ppd
                             where ppd_category_type = 'A' and price >= {{MIN_PRICE}});

create or replace table dim_tenure as
select row_number() over (order by sort_order) as tenure_key, tenure_code, tenure_name
from (values ('F', 'Freehold', 1), ('L', 'Leasehold', 2), ('U', 'Unknown', 3)) as t(tenure_code, tenure_name, sort_order)
where tenure_code in (select distinct duration from stg_ppd
                      where ppd_category_type = 'A' and price >= {{MIN_PRICE}});

create or replace table dim_new_build as
select row_number() over (order by sort_order) as new_build_key, new_build_code, new_build_name
from (values ('N', 'Existing property', 1), ('Y', 'New build', 2)) as t(new_build_code, new_build_name, sort_order)
where new_build_code in (select distinct old_new from stg_ppd
                         where ppd_category_type = 'A' and price >= {{MIN_PRICE}});
