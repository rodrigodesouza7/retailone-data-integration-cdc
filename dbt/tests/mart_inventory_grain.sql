select store_id,product_id from {{ ref('mart_inventory') }} group by store_id,product_id having count(*) <> 1
