select refund_id, payment_id, amount, status, created_at, resolved_at
from {{ source('silver', 'refunds') }}
