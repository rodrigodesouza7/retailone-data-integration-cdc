select customer_id, customer_code, is_active
from {{ source('silver', 'customers') }}
