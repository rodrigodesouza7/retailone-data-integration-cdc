select return_id, sale_id, occurred_at
from {{ source('silver', 'returns') }}
