select sale_date,store_id,product_id from {{ ref('mart_product_sales') }} group by sale_date,store_id,product_id having count(*) <> 1
