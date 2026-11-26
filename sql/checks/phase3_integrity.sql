
-- ============================================================
-- RetailOne - Retail Data Integration & CDC Platform
-- Phase 3 - Commercial Integrity Checks
-- Target: PostgreSQL OLTP
-- File: sql/checks/phase3_integrity.sql
-- ============================================================

BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY;


-- 01. Sales without items
-- Expected: zero rows

SELECT s.sale_id, s.status
FROM retail.sales AS s
WHERE NOT EXISTS (
    SELECT 1
    FROM retail.sale_items AS si
    WHERE si.sale_id = s.sale_id
);


-- 02. Canceled sales with inventory deductions
-- Expected: zero rows

SELECT s.sale_id, im.movement_id
FROM retail.sales AS s
JOIN retail.sale_items AS si
    ON si.sale_id = s.sale_id
JOIN retail.inventory_movements AS im
    ON im.sale_item_id = si.sale_item_id
WHERE s.status = 'CANCELED'
    AND im.type = 'SALE';


-- 03. Duplicate inventory deductions
-- Expected: zero rows

SELECT
    sale_item_id,
    COUNT(*) AS movement_count
FROM retail.inventory_movements
WHERE type = 'SALE'
GROUP BY sale_item_id
HAVING COUNT(*) > 1;


-- 04. Sales with missing or incorrect inventory deductions
-- Expected: zero rows

SELECT
    si.sale_item_id,
    si.quantity AS sold_quantity,
    COALESCE(SUM(im.quantity_delta), 0) AS inventory_delta
FROM retail.sale_items AS si
JOIN retail.sales AS s
    ON s.sale_id = si.sale_id
LEFT JOIN retail.inventory_movements AS im
    ON im.sale_item_id = si.sale_item_id
    AND im.type = 'SALE'
WHERE s.status IN (
    'COMPLETED',
    'PARTIALLY_RETURNED',
    'RETURNED'
)
GROUP BY si.sale_item_id, si.quantity
HAVING COALESCE(SUM(im.quantity_delta), 0) <> -si.quantity;


-- 05. Returned quantity exceeds original sale quantity
-- Expected: zero rows

SELECT
    si.sale_item_id,
    si.quantity AS sold_quantity,
    SUM(ri.quantity) AS returned_quantity
FROM retail.sale_items AS si
JOIN retail.return_items AS ri
    ON ri.sale_item_id = si.sale_item_id
GROUP BY si.sale_item_id, si.quantity
HAVING SUM(ri.quantity) > si.quantity;


-- 06. Return items linked to a different sale
-- Expected: zero rows

SELECT
    ri.return_item_id,
    r.sale_id AS return_sale_id,
    si.sale_id AS original_sale_id
FROM retail.return_items AS ri
JOIN retail.returns AS r
    ON r.return_id = ri.return_id
JOIN retail.sale_items AS si
    ON si.sale_item_id = ri.sale_item_id
WHERE r.sale_id <> si.sale_id;


-- 07. Refunds exceeding original payment amount
-- Expected: zero rows

SELECT
    p.payment_id,
    p.amount AS original_amount,
    SUM(r.amount) AS reserved_refund_amount
FROM retail.payments AS p
JOIN retail.refunds AS r
    ON r.payment_id = p.payment_id
WHERE r.status IN ('PENDING', 'COMPLETED')
GROUP BY p.payment_id, p.amount
HAVING SUM(r.amount) > p.amount;


-- 08. Restocked quantity exceeds returned quantity
-- Expected: zero rows

SELECT
    ri.return_item_id,
    ri.quantity AS returned_quantity,
    SUM(im.quantity_delta) AS restocked_quantity
FROM retail.return_items AS ri
JOIN retail.inventory_movements AS im
    ON im.return_item_id = ri.return_item_id
WHERE im.type = 'RETURN'
GROUP BY ri.return_item_id, ri.quantity
HAVING SUM(im.quantity_delta) > ri.quantity;


-- 09. Financial reconciliation

WITH approved_payments AS (
    SELECT COALESCE(SUM(amount), 0) AS gross_amount
    FROM retail.payments
    WHERE status IN (
        'APPROVED',
        'PARTIALLY_REFUNDED',
        'REFUNDED'
    )
),
completed_refunds AS (
    SELECT COALESCE(SUM(amount), 0) AS refunded_amount
    FROM retail.refunds
    WHERE status = 'COMPLETED'
)
SELECT
    p.gross_amount,
    r.refunded_amount,
    p.gross_amount - r.refunded_amount AS net_receipts
FROM approved_payments AS p
CROSS JOIN completed_refunds AS r;


-- 10. Inventory reconciliation

SELECT
    COALESCE(
        SUM(quantity_delta) FILTER (WHERE type = 'RECEIPT'),
        0
    ) AS received_quantity,

    COALESCE(
        SUM(quantity_delta) FILTER (WHERE type = 'SALE'),
        0
    ) AS sales_delta,

    COALESCE(
        SUM(quantity_delta) FILTER (WHERE type = 'RETURN'),
        0
    ) AS returned_quantity,

    COALESCE(
        SUM(quantity_delta) FILTER (WHERE type = 'ADJUSTMENT'),
        0
    ) AS adjustment_delta,

    COALESCE(SUM(quantity_delta), 0) AS final_balance

FROM retail.inventory_movements;


COMMIT;

-- ============================================================
-- End of Phase 3 commercial integrity checks
-- ============================================================
