select store_id,product_id,sum(quantity_delta) balance from {{ ref('fct_inventory_movements') }} group by store_id,product_id
