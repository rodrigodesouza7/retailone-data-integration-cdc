select * from {{ ref('mart_inventory') }} where balance < 0
