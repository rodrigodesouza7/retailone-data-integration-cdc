"""Read-only local acceptance checks; run with source writes paused."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from retail_data.common.database import connect
from retail_data.bronze.records import epoch
from retail_data.common.identity import deployment
from retail_data.silver.model import COLUMNS
from reconcile_gold import reconcile

GOLD = {'dim_customers','dim_products','dim_stores','dim_date','fct_sales',
        'fct_sale_items','fct_payments','fct_refunds','fct_return_items',
        'fct_inventory_movements','mart_sales_daily','mart_product_sales',
        'mart_payment_methods','mart_inventory','dim_history'}

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def main():
    from psycopg import sql
    source, kafka = deployment()
    stream = epoch(kafka)
    with connect('analytics','admin') as db:
        db.rollback()
        db.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
        counts = dict(db.execute('SELECT parse_status,count(*) FROM bronze.events WHERE stream_epoch=%s GROUP BY parse_status',(stream,)).fetchall())
        errors = db.execute('SELECT count(*) FROM bronze.errors WHERE stream_epoch=%s',(stream,)).fetchone()[0]
        require(not errors and not counts.get('invalid'), 'Bronze errors present')
        require(db.execute('SELECT count(*) FROM bronze.events WHERE stream_epoch=%s AND source_epoch<>%s',(stream,source)).fetchone()[0]==0,'Unexpected source identity')
        checkpoints = db.execute('SELECT count(*) FROM bronze.checkpoints WHERE stream_epoch=%s',(stream,)).fetchone()[0]
        require(checkpoints == 11,'Checkpoint count mismatch')
        rows = {t: db.execute(sql.SQL('SELECT count(*) FROM {}').format(sql.Identifier('silver',t))).fetchone()[0] for t in COLUMNS}
        grants = dict(db.execute("SELECT table_name,has_table_privilege('analytics_readonly',format('%I.%I',table_schema,table_name),'SELECT') FROM information_schema.tables WHERE table_schema='gold' AND table_type='BASE TABLE'").fetchall())
        require(set(grants)==GOLD and all(grants.values()),'Gold tables or read grants mismatch')
        for table in GOLD:
            require(not db.execute("SELECT has_table_privilege('analytics_readonly',%s,'INSERT,UPDATE,DELETE,TRUNCATE')",('gold.'+table,)).fetchone()[0], 'Unexpected Gold write privilege')
        require(not db.execute("SELECT has_table_privilege('analytics_ingest','bronze.events','UPDATE,DELETE,TRUNCATE')").fetchone()[0], 'Bronze mutation privilege')
        print(json.dumps({'bronze':counts,'errors':errors,'checkpoints':checkpoints,'silver':rows,'silver_total':sum(rows.values()),'gold_readable':len(grants)},sort_keys=True))
    reconcile()
    print('FINAL LOCAL AUDIT: PASS')
if __name__=='__main__': main()
