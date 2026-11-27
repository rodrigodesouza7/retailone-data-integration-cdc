select payment_id,sum(amount) refunded_amount from {{ ref('stg_refunds') }} where status='COMPLETED' group by payment_id
