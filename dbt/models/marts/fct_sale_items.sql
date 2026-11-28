select i.*, hp.version_id as product_version_id, hs.version_id as store_version_id, hc.version_id as customer_version_id, s.store_id,s.customer_id,s.status,(s.created_at at time zone 'UTC')::date sale_date,
case when s.completed_at is not null then i.quantity*i.unit_price else 0 end gross_revenue,
case when s.completed_at is not null then i.discount_amount else 0 end commercial_discount,
coalesce(r.returned_quantity,0) returned_quantity,coalesce(r.returned_net,0) returned_net,
case when s.completed_at is not null then i.quantity*i.unit_price-i.discount_amount-coalesce(r.returned_net,0) else 0 end net_revenue
from {{ ref('stg_sale_items') }} i join {{ ref('stg_sales') }} s using(sale_id) left join {{ ref('int_item_returns') }} r using(sale_item_id)

left join {{ source('silver','lineage') }} l on l.topic='retailone_v2.retail.sales' and l.entity_id=s.sale_id and not l.deleted
left join {{ ref('dim_history') }} hp on hp.entity='products' and hp.entity_id=i.product_id
 and hp.stream_epoch=l.stream_epoch and hp.source_epoch=l.source_epoch
 and hp.valid_from<=s.created_at and (hp.valid_to is null or s.created_at<hp.valid_to)
left join {{ ref('dim_history') }} hs on hs.entity='stores' and hs.entity_id=s.store_id
 and hs.stream_epoch=l.stream_epoch and hs.source_epoch=l.source_epoch
 and hs.valid_from<=s.created_at and (hs.valid_to is null or s.created_at<hs.valid_to)
left join {{ ref('dim_history') }} hc on hc.entity='customers' and hc.entity_id=s.customer_id
 and hc.stream_epoch=l.stream_epoch and hc.source_epoch=l.source_epoch
 and hc.valid_from<=s.created_at and (hc.valid_to is null or s.created_at<hc.valid_to)
