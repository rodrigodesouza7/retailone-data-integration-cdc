"""Opt-in commercial migration smoke test; isolated Docker database."""
import os
from pathlib import Path
from datetime import datetime, timezone, timedelta
from uuid import uuid4
import json
import pytest
from test_migration_runner import sandbox, m

pytestmark = pytest.mark.skipif(os.getenv('RETAIL_MIGRATION_INTEGRATION') != '1', reason='Explicit opt-in required')

@pytest.mark.parametrize('sandbox', ['oltp'], indirect=True)
def test_commercial_lifecycle(sandbox):
    import psycopg
    conn, kwargs, target, schema, owner = sandbox
    for role in ('oltp_app', 'oltp_cdc', 'oltp_readonly'):
        conn.execute(f'CREATE ROLE {role} NOLOGIN')
        conn.execute(f'GRANT USAGE ON SCHEMA retail TO {role}')
    conn.execute('ALTER DEFAULT PRIVILEGES FOR ROLE oltp_owner REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC')
    path = Path(__file__).resolve().parents[2] / 'sql/migrations/oltp'
    migrations = m.discover(path)
    assert len(migrations) == 4
    cluster = m.identity(conn, target)
    m.run(conn, target, migrations, True, cluster)
    assert len(m.history(conn, m.TARGETS[target][1])) == 4
    assert conn.execute("SELECT count(*) FROM pg_publication_tables WHERE pubname='retail_cdc' AND schemaname='retail'").fetchone()[0] == 10
    store, product, customer, sale, item, payment, ret, ri, refund = [uuid4() for _ in range(9)]
    t = datetime.now(timezone.utc)
    def call(name, *args):
        conn.execute('SELECT retail.' + name + '(' + ','.join(['%s'] * len(args)) + ')', args)
    conn.execute('SET ROLE oltp_app')
    try:
        call('create_store', store, 'Test store', 'PHYSICAL')
        call('create_product', product, 'SKU-1', 'Test product', 'Test', 10, t)
        call('create_customer', customer, 'C-1')
        movement = uuid4()
        call('stock_entry', movement, store, product, 5, 'RECEIPT', t)
        call('stock_entry', movement, store, product, 5, 'RECEIPT', t)
        with pytest.raises(psycopg.Error):
            call('stock_entry', uuid4(), store, product, -6, 'ADJUSTMENT', t)
        call('open_sale', sale, store, customer, t)
        call('add_sale_item', item, sale, product, 2, 10, 0, 0)
        call('open_payment', payment, sale, 20, 'PIX', t)
        call('resolve_payment', payment, 'APPROVED', t)
        call('complete_sale', sale, t)
        call('complete_sale', sale, t)
        assert conn.execute('SELECT sum(quantity_delta) FROM retail.inventory_movements').fetchone()[0] == 3
        from psycopg.types.json import Jsonb
        payload = Jsonb([dict(return_item_id=str(ri), sale_item_id=str(item), quantity=2)])
        call('accept_return', ret, sale, t+timedelta(seconds=1), payload)
        call('restock_return', uuid4(), ri, 2, t+timedelta(seconds=2))
        call('open_refund', refund, payment, 20, t+timedelta(seconds=2))
        call('resolve_refund', refund, 'COMPLETED', t+timedelta(seconds=3))
        assert conn.execute('SELECT status FROM retail.sales WHERE sale_id=%s',(sale,)).fetchone()[0] == 'RETURNED'
        assert conn.execute('SELECT status FROM retail.payments WHERE payment_id=%s',(payment,)).fetchone()[0] == 'REFUNDED'
        assert conn.execute('SELECT sum(quantity_delta) FROM retail.inventory_movements').fetchone()[0] == 5
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute('DELETE FROM retail.sales')
    finally:
        conn.execute('RESET ROLE')
