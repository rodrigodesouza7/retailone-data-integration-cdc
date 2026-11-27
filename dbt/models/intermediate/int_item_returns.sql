select sale_item_id, sum(quantity) returned_quantity, sum(net_amount) returned_net, sum(tax_amount) returned_tax from {{ ref('stg_return_items') }} group by sale_item_id
