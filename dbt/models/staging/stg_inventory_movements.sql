select movement_id, store_id, product_id, quantity_delta, type, occurred_at, sale_item_id, return_item_id
from {{ source('silver', 'inventory_movements') }}
