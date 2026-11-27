select payment_id, sale_id, amount, method, status, created_at, approved_at, updated_at
from {{ source('silver', 'payments') }}
