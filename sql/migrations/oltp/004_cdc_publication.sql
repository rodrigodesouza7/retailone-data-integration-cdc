CREATE PUBLICATION retail_cdc FOR TABLE
    retail.stores,
    retail.products,
    retail.customers,
    retail.sales,
    retail.sale_items,
    retail.payments,
    retail.returns,
    retail.return_items,
    retail.refunds,
    retail.inventory_movements;
