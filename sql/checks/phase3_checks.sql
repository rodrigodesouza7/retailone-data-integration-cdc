
-- ============================================================
-- RetailOne - Retail Data Integration & CDC Platform
-- Phase 3 - Operational Data Quality Checks
-- Target: PostgreSQL OLTP
-- File: sql/checks/phase3_checks.sql
-- ============================================================


-- ============================================================
-- 01. Commercial table counts
-- ============================================================

SELECT 'stores' AS entity, COUNT(*) AS total
FROM retail.stores

UNION ALL

SELECT 'products', COUNT(*)
FROM retail.products

UNION ALL

SELECT 'customers', COUNT(*)
FROM retail.customers

UNION ALL

SELECT 'sales', COUNT(*)
FROM retail.sales

UNION ALL

SELECT 'sale_items', COUNT(*)
FROM retail.sale_items

UNION ALL

SELECT 'payments', COUNT(*)
FROM retail.payments

UNION ALL

SELECT 'returns', COUNT(*)
FROM retail.returns

UNION ALL

SELECT 'return_items', COUNT(*)
FROM retail.return_items

UNION ALL

SELECT 'refunds', COUNT(*)
FROM retail.refunds

UNION ALL

SELECT 'inventory_movements', COUNT(*)
FROM retail.inventory_movements;


-- ============================================================
-- 02. Sales by status
-- ============================================================

SELECT
    status,
    COUNT(*) AS total
FROM retail.sales
GROUP BY status
ORDER BY status;


-- ============================================================
-- 03. Payments by status
-- ============================================================

SELECT
    status,
    COUNT(*) AS total,
    SUM(amount) AS amount
FROM retail.payments
GROUP BY status
ORDER BY status;


-- ============================================================
-- 04. Inventory movements by type
-- ============================================================

SELECT
    type AS movement_type,
    COUNT(*) AS total,
    SUM(quantity_delta) AS quantity
FROM retail.inventory_movements
GROUP BY type
ORDER BY type;


-- ============================================================
-- 05. Negative inventory balances
-- Expected result: zero rows
-- ============================================================

SELECT
    store_id,
    product_id,
    SUM(quantity_delta) AS balance
FROM retail.inventory_movements
GROUP BY
    store_id,
    product_id
HAVING SUM(quantity_delta) < 0;


-- ============================================================
-- 06. Refunds by status
-- ============================================================

SELECT
    status,
    COUNT(*) AS total,
    SUM(amount) AS amount
FROM retail.refunds
GROUP BY status
ORDER BY status;


-- ============================================================
-- 07. CDC publication tables
-- Expected result: 10 tables
-- ============================================================

SELECT
    schemaname,
    tablename
FROM pg_publication_tables
WHERE pubname = 'retail_cdc'
ORDER BY tablename;


-- ============================================================
-- 08. Logical replication configuration
-- Expected result: logical
-- ============================================================

SHOW wal_level;


-- ============================================================
-- 09. Replica identity configuration
-- Expected result: d (DEFAULT)
-- ============================================================

SELECT
    c.relname AS table_name,
    c.relreplident AS replica_identity
FROM pg_class AS c
INNER JOIN pg_namespace AS n
    ON n.oid = c.relnamespace
WHERE n.nspname = 'retail'
    AND c.relkind = 'r'
ORDER BY c.relname;


-- ============================================================
-- End of Phase 3 operational data quality checks
-- ============================================================
