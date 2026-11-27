select i.*, s.store_id,s.customer_id,s.status,(s.created_at at time zone 'UTC')::date sale_date,
case when s.completed_at is not null then i.quantity*i.unit_price else 0 end gross_revenue,
case when s.completed_at is not null then i.discount_amount else 0 end commercial_discount,
coalesce(r.returned_quantity,0) returned_quantity,coalesce(r.returned_net,0) returned_net,
case when s.completed_at is not null then i.quantity*i.unit_price-i.discount_amount-coalesce(r.returned_net,0) else 0 end net_revenue
from {{ ref('stg_sale_items') }} i join {{ ref('stg_sales') }} s using(sale_id) left join {{ ref('int_item_returns') }} r using(sale_item_id)
