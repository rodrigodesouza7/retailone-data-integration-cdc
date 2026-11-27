select sale_id, store_id, customer_id, status, created_at, completed_at, canceled_at, updated_at
from {{ source('silver', 'sales') }}
