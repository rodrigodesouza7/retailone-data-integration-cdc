select method from {{ ref('mart_payment_methods') }} group by method having count(*) <> 1
