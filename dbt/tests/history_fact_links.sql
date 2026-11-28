select f.sale_item_id from {{ ref('fct_sale_items') }} f
join {{ ref('fct_sales') }} s using(sale_id)
{% for col,entity,key in [('product_version_id','products','product_id'),('store_version_id','stores','store_id'),('customer_version_id','customers','customer_id')] %}
left join {{ ref('dim_history') }} h{{ loop.index }} on h{{ loop.index }}.version_id=f.{{ col }}
{% endfor %}
where false
{% for col,entity,key in [('product_version_id','products','product_id'),('store_version_id','stores','store_id'),('customer_version_id','customers','customer_id')] %}
or (f.{{ col }} is not null and (h{{ loop.index }}.version_id is null or h{{ loop.index }}.entity<>'{{ entity }}' or h{{ loop.index }}.entity_id<>f.{{ key }} or s.created_at<h{{ loop.index }}.valid_from or s.created_at>=h{{ loop.index }}.valid_to))
{% endfor %}
