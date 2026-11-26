CREATE TABLE retail.stores (
    store_id uuid PRIMARY KEY,
    name text NOT NULL CHECK (btrim(name) <> ''),
    channel text NOT NULL CHECK (channel IN ('PHYSICAL','DIGITAL')),
    is_active boolean NOT NULL DEFAULT true
);
CREATE TABLE retail.products (
    product_id uuid PRIMARY KEY,
    sku text NOT NULL UNIQUE CHECK (btrim(sku) <> ''),
    name text NOT NULL CHECK (btrim(name) <> ''),
    category text NOT NULL CHECK (btrim(category) <> ''),
    current_price numeric(14,2) NOT NULL CHECK (current_price >= 0 AND current_price <> 'NaN'::numeric),
    updated_at timestamptz NOT NULL,
    is_active boolean NOT NULL DEFAULT true
);
CREATE TABLE retail.customers (
    customer_id uuid PRIMARY KEY,
    customer_code text NOT NULL UNIQUE CHECK (btrim(customer_code) <> ''),
    is_active boolean NOT NULL DEFAULT true
);
CREATE TABLE retail.sales (
    sale_id uuid PRIMARY KEY,
    store_id uuid NOT NULL REFERENCES retail.stores ON DELETE RESTRICT ON UPDATE RESTRICT,
    customer_id uuid REFERENCES retail.customers ON DELETE RESTRICT ON UPDATE RESTRICT,
    status text NOT NULL CHECK (status IN ('PENDING','COMPLETED','CANCELED','PARTIALLY_RETURNED','RETURNED')),
    created_at timestamptz NOT NULL,
    completed_at timestamptz,
    canceled_at timestamptz,
    updated_at timestamptz NOT NULL,
    CHECK (updated_at >= created_at),
    CHECK (completed_at IS NULL OR completed_at BETWEEN created_at AND updated_at),
    CHECK (canceled_at IS NULL OR canceled_at BETWEEN created_at AND updated_at),
    CHECK ((status = 'PENDING' AND completed_at IS NULL AND canceled_at IS NULL)
        OR (status = 'CANCELED' AND completed_at IS NULL AND canceled_at IS NOT NULL)
        OR (status IN ('COMPLETED','PARTIALLY_RETURNED','RETURNED') AND completed_at IS NOT NULL AND canceled_at IS NULL))
);
CREATE TABLE retail.sale_items (
    sale_item_id uuid PRIMARY KEY,
    sale_id uuid NOT NULL REFERENCES retail.sales ON DELETE RESTRICT ON UPDATE RESTRICT,
    product_id uuid NOT NULL REFERENCES retail.products ON DELETE RESTRICT ON UPDATE RESTRICT,
    quantity integer NOT NULL CHECK (quantity > 0),
    unit_price numeric(14,2) NOT NULL CHECK (unit_price >= 0 AND unit_price <> 'NaN'::numeric),
    discount_amount numeric(14,2) NOT NULL DEFAULT 0 CHECK (discount_amount >= 0 AND discount_amount <> 'NaN'::numeric),
    tax_amount numeric(14,2) NOT NULL DEFAULT 0 CHECK (tax_amount >= 0 AND tax_amount <> 'NaN'::numeric),
    CHECK (quantity * unit_price <= 999999999999.99),
    CHECK (discount_amount <= quantity * unit_price)
);
CREATE TABLE retail.payments (
    payment_id uuid PRIMARY KEY,
    sale_id uuid NOT NULL REFERENCES retail.sales ON DELETE RESTRICT ON UPDATE RESTRICT,
    amount numeric(14,2) NOT NULL CHECK (amount > 0 AND amount <> 'NaN'::numeric),
    method text NOT NULL CHECK (method IN ('CASH','PIX','CREDIT_CARD','DEBIT_CARD')),
    status text NOT NULL CHECK (status IN ('PENDING','APPROVED','FAILED','PARTIALLY_REFUNDED','REFUNDED')),
    created_at timestamptz NOT NULL,
    approved_at timestamptz,
    updated_at timestamptz NOT NULL,
    CHECK (updated_at >= created_at),
    CHECK (approved_at IS NULL OR approved_at BETWEEN created_at AND updated_at),
    CHECK ((status IN ('PENDING','FAILED') AND approved_at IS NULL)
        OR (status IN ('APPROVED','PARTIALLY_REFUNDED','REFUNDED') AND approved_at IS NOT NULL))
);
CREATE TABLE retail.returns (
    return_id uuid PRIMARY KEY,
    sale_id uuid NOT NULL REFERENCES retail.sales ON DELETE RESTRICT ON UPDATE RESTRICT,
    occurred_at timestamptz NOT NULL
);
CREATE TABLE retail.return_items (
    return_item_id uuid PRIMARY KEY,
    return_id uuid NOT NULL REFERENCES retail.returns ON DELETE RESTRICT ON UPDATE RESTRICT,
    sale_item_id uuid NOT NULL REFERENCES retail.sale_items ON DELETE RESTRICT ON UPDATE RESTRICT,
    quantity integer NOT NULL CHECK (quantity > 0),
    net_amount numeric(14,2) NOT NULL CHECK (net_amount >= 0 AND net_amount <> 'NaN'::numeric),
    tax_amount numeric(14,2) NOT NULL CHECK (tax_amount >= 0 AND tax_amount <> 'NaN'::numeric),
    UNIQUE (return_id, sale_item_id)
);
CREATE TABLE retail.refunds (
    refund_id uuid PRIMARY KEY,
    payment_id uuid NOT NULL REFERENCES retail.payments ON DELETE RESTRICT ON UPDATE RESTRICT,
    amount numeric(14,2) NOT NULL CHECK (amount > 0 AND amount <> 'NaN'::numeric),
    status text NOT NULL CHECK (status IN ('PENDING','COMPLETED','FAILED')),
    created_at timestamptz NOT NULL,
    resolved_at timestamptz,
    CHECK (resolved_at IS NULL OR resolved_at >= created_at),
    CHECK ((status = 'PENDING' AND resolved_at IS NULL)
        OR (status IN ('COMPLETED','FAILED') AND resolved_at IS NOT NULL))
);
CREATE TABLE retail.inventory_movements (
    movement_id uuid PRIMARY KEY,
    store_id uuid NOT NULL REFERENCES retail.stores ON DELETE RESTRICT ON UPDATE RESTRICT,
    product_id uuid NOT NULL REFERENCES retail.products ON DELETE RESTRICT ON UPDATE RESTRICT,
    quantity_delta integer NOT NULL CHECK (quantity_delta <> 0),
    type text NOT NULL,
    occurred_at timestamptz NOT NULL,
    sale_item_id uuid REFERENCES retail.sale_items ON DELETE RESTRICT ON UPDATE RESTRICT,
    return_item_id uuid REFERENCES retail.return_items ON DELETE RESTRICT ON UPDATE RESTRICT,
    CHECK ((type = 'SALE' AND quantity_delta < 0 AND sale_item_id IS NOT NULL AND return_item_id IS NULL)
        OR (type = 'RETURN' AND quantity_delta > 0 AND return_item_id IS NOT NULL AND sale_item_id IS NULL)
        OR (type = 'RECEIPT' AND quantity_delta > 0 AND sale_item_id IS NULL AND return_item_id IS NULL)
        OR (type = 'ADJUSTMENT' AND sale_item_id IS NULL AND return_item_id IS NULL))
);
