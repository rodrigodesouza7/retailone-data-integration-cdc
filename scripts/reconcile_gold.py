"""Independent source totals and Gold mart reconciliation; run while writes are paused."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from retail_data.common.database import connect

def metrics(db,schema):
    # schema is internal constant, never user input.
    return db.execute(f"""select
    (select coalesce(sum(i.quantity*i.unit_price),0) from {schema}.sale_items i join {schema}.sales s using(sale_id) where s.completed_at is not null),
    (select coalesce(sum(i.quantity*i.unit_price-i.discount_amount),0) from {schema}.sale_items i join {schema}.sales s using(sale_id) where s.completed_at is not null)-(select coalesce(sum(net_amount),0) from {schema}.return_items),
    (select coalesce(sum(amount),0) from {schema}.payments where status in ('APPROVED','PARTIALLY_REFUNDED','REFUNDED')),
    (select coalesce(sum(amount),0) from {schema}.refunds where status='COMPLETED'),
    (select coalesce(sum(quantity_delta),0) from {schema}.inventory_movements)""").fetchone()

def reconcile():
    with connect('oltp','readonly') as o, connect('analytics','transform') as a, connect('analytics','readonly') as r:
        expected=metrics(o,'retail'); silver=metrics(a,'silver')
        gold=r.execute("""select (select coalesce(sum(gross_revenue),0) from gold.mart_sales_daily), (select coalesce(sum(net_revenue),0) from gold.mart_sales_daily), (select coalesce(sum(gross_receipts),0) from gold.mart_payment_methods), (select coalesce(sum(refunded_amount),0) from gold.mart_payment_methods), (select coalesce(sum(balance),0) from gold.mart_inventory)""").fetchone()
        if expected!=silver or expected!=gold: raise RuntimeError(f'Reconciliation mismatch: {expected}, {silver}, {gold}')
        product=r.execute('select coalesce(sum(gross_revenue),0),coalesce(sum(net_revenue),0) from gold.mart_product_sales').fetchone()
        if product!=expected[:2]: raise RuntimeError('Product mart mismatch')
        for name,value in zip(('gross_revenue','net_revenue','gross_receipts','refunds','inventory_balance'),gold): print(f'{name}: {value} PASS')
        print(f'net_receipts: {gold[2]-gold[3]} PASS')
    print('GOLD RECONCILIATION: PASS')
if __name__=='__main__': reconcile()
