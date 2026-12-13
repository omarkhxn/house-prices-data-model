-- DIMENSION: date. One row per calendar day, no gaps, covering every year that has sales.
-- The key is the number yyyymmdd (20240315), easy to read and sorts in date order.
create or replace table dim_date as
select
    cast(strftime(d, '%Y%m%d') as integer)        as date_key,
    cast(d as date)                               as date,
    year(d)                                       as year,
    quarter(d)                                    as quarter_number,
    'Q' || quarter(d)                             as quarter_name,
    month(d)                                      as month_number,
    strftime(d, '%B')                             as month_name,
    strftime(d, '%b')                             as month_short,
    strftime(d, '%Y-%m')                          as year_month,
    cast(date_trunc('month', d) as date)          as month_start_date,
    strftime(d, '%A')                             as day_name,
    isodow(d)                                     as day_of_week_number
from (
    select unnest(generate_series(
        make_date((select min(year(sale_date)) from stg_ppd), 1, 1),
        make_date((select max(year(sale_date)) from stg_ppd), 12, 31),
        interval 1 day)) as d
);
