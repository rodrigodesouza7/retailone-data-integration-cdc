select sale_date,store_id from {{ ref('mart_sales_daily') }} group by sale_date,store_id having count(*) <> 1
