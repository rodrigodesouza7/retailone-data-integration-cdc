select store_id, name, channel, is_active
from {{ source('silver', 'stores') }}
