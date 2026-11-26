"""Commercial concurrency and rollback tests in disposable PostgreSQL."""
import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import datetime, timezone, timedelta
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg.types.json import Jsonb
from test_migration_runner import sandbox, m

pytestmark = pytest.mark.skipif(os.getenv('RETAIL_MIGRATION_INTEGRATION') != '1', reason='Explicit opt-in required')


def call(conn, name, *args):
    conn.execute('SELECT retail.' + name + '(' + ','.join(['%s'] * len(args)) + ')', args)


@pytest.mark.parametrize('sandbox', ['oltp'], indirect=True)
def test_concurrency_and_rollback(sandbox):
    conn, kwargs, target, _, _ = sandbox
    for role in ('oltp_app', 'oltp_cdc', 'oltp_readonly'):
        conn.execute(f'CREATE ROLE {role} NOLOGIN')
        conn.execute(f'GRANT USAGE ON SCHEMA retail TO {role}')
    conn.execute('ALTER DEFAULT PRIVILEGES FOR ROLE oltp_owner REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC')
    migrations = m.discover(Path(__file__).resolve().parents[2] / 'sql/migrations/oltp')
    m.run(conn, target, migrations, True, m.identity(conn, target))
    store, product, customer = (uuid4() for _ in range(3))
    t = datetime.now(timezone.utc)
    later = t + timedelta(seconds=1)
    conn.execute('SET ROLE oltp_app')
    call(conn, 'create_store', store, 'Concurrency store', 'PHYSICAL')
    call(conn, 'create_product', product, 'RACE-1', 'Product', 'Test', 10, t)
    call(conn, 'create_customer', customer, 'RACE-C')
    call(conn, 'stock_entry', uuid4(), store, product, 5, 'RECEIPT', t)

    def race(name, args1, args2, expected_error):
        barrier = Barrier(2)
        def worker(args):
            with psycopg.connect(**kwargs) as c:
                c.execute('SET ROLE oltp_app')
                c.execute("SET statement_timeout = '10s'")
                barrier.wait(timeout=10)
                try:
                    call(c, name, *args)
                    return True
                except psycopg.errors.RaiseException as exc:
                    assert expected_error in str(exc)
                    return False
        with ThreadPoolExecutor(max_workers=2) as pool:
            a = pool.submit(worker, args1)
            b = pool.submit(worker, args2)
            results = [a.result(timeout=20), b.result(timeout=20)]
        assert sorted(results) == [False, True]
        return results

    sales = [(uuid4(), uuid4()) for _ in range(2)]
    for sale, item in sales:
        call(conn, 'open_sale', sale, store, customer, t)
        call(conn, 'add_sale_item', item, sale, product, 4, 10, 0, 0)
    results = race('complete_sale', (sales[0][0], t), (sales[1][0], t), 'Insufficient stock')
    sale, item = sales[results.index(True)]
    assert conn.execute("SELECT count(*) FROM retail.sales WHERE status='COMPLETED'").fetchone()[0] == 1
    assert conn.execute('SELECT sum(quantity_delta) FROM retail.inventory_movements').fetchone()[0] == 1
    race('stock_entry', (uuid4(), store, product, -1, 'ADJUSTMENT', t), (uuid4(), store, product, -1, 'ADJUSTMENT', t), 'Insufficient stock')
    assert conn.execute('SELECT sum(quantity_delta) FROM retail.inventory_movements').fetchone()[0] == 0

    def return_args():
        return (uuid4(), sale, later, Jsonb([dict(return_item_id=str(uuid4()), sale_item_id=str(item), quantity=3)]))
    race('accept_return', return_args(), return_args(), 'Invalid return quantity')
    assert conn.execute('SELECT sum(quantity) FROM retail.return_items').fetchone()[0] == 3
    payment = uuid4()
    call(conn, 'open_payment', payment, sale, 40, 'PIX', t)
    call(conn, 'resolve_payment', payment, 'APPROVED', t)
    race('open_refund', (uuid4(), payment, 30, later), (uuid4(), payment, 30, later), 'Invalid refund')
    assert conn.execute('SELECT sum(amount) FROM retail.refunds').fetchone()[0] == 30

    # A successful write followed by a failing operation must roll back together.
    movement = uuid4()
    with pytest.raises(psycopg.errors.RaiseException, match='Insufficient stock'):
        with conn.transaction():
            call(conn, 'stock_entry', movement, store, product, 2, 'RECEIPT', later)
            call(conn, 'stock_entry', uuid4(), store, product, -3, 'ADJUSTMENT', later)
    assert conn.execute('SELECT count(*) FROM retail.inventory_movements WHERE movement_id=%s', (movement,)).fetchone()[0] == 0
    assert conn.execute('SELECT sum(quantity_delta) FROM retail.inventory_movements').fetchone()[0] == 0
    conn.execute('RESET ROLE')
