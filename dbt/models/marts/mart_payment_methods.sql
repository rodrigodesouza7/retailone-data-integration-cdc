select method,sum(gross_receipts) gross_receipts,sum(refunded_amount) refunded_amount,sum(net_receipts) net_receipts from {{ ref('fct_payments') }} group by method
