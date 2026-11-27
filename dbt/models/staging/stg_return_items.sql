select return_item_id, return_id, sale_item_id, quantity, net_amount, tax_amount
from {{ source('silver', 'return_items') }}
