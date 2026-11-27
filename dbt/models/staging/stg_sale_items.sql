select sale_item_id, sale_id, product_id, quantity, unit_price, discount_amount, tax_amount
from {{ source('silver', 'sale_items') }}
