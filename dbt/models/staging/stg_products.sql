select product_id, sku, name, category, current_price, updated_at, is_active
from {{ source('silver', 'products') }}
