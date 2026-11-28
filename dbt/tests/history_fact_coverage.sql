select f.sale_item_id from {{ ref('fct_sale_items') }} f
join {{ ref('fct_sales') }} s using(sale_id)
join {{ source('silver','lineage') }} l on l.topic='retailone_v2.retail.sales' and l.entity_id=s.sale_id and not l.deleted
join {{ ref('dim_history') }} h on h.stream_epoch=l.stream_epoch and h.source_epoch=l.source_epoch
and h.valid_from<=s.created_at and (h.valid_to is null or s.created_at<h.valid_to)
where (h.entity='products' and h.entity_id=f.product_id and f.product_version_id is distinct from h.version_id)
   or (h.entity='stores' and h.entity_id=f.store_id and f.store_version_id is distinct from h.version_id)
   or (h.entity='customers' and h.entity_id=f.customer_id and f.customer_version_id is distinct from h.version_id)
