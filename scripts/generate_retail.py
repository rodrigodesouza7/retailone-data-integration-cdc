"""Generate synthetic RetailOne transactions through the OLTP application role."""
import argparse
import random
import sys
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from faker import Faker
from psycopg.types.json import Jsonb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from retail_data.common.database import connect


def generate(sales: int, seed: int, days: int = 1):
    rng = random.Random(seed)
    fake = Faker('pt_BR')
    fake.seed_instance(seed)
    batch = uuid4().hex[:16]
    t = datetime.now(timezone.utc) - timedelta(days=days)
    counts = dict(completed=0, canceled=0, returned=0, partial_returns=0)
    with connect('oltp', 'app') as conn:
        def call(name, *args):
            # Names are fixed by this script, never supplied by the CLI.
            conn.execute('SELECT retail.' + name + '(' + ','.join(['%s'] * len(args)) + ')', args)
        stores = [uuid4(), uuid4()]
        for store, channel in zip(stores, ('PHYSICAL', 'DIGITAL')):
            call('create_store', store, f'Loja sintética {batch} {channel}', channel)
        products = []
        for i in range(10):
            product = uuid4()
            price = Decimal(rng.randint(500, 20000)) / 100
            call('create_product', product, f'{batch}-{i}', fake.word(), 'Synthetic', price, t)
            products.append((product, price))
            for store in stores:
                call('stock_entry', uuid4(), store, product, sales * 3, 'RECEIPT', t)
        customers = [uuid4() for _ in range(10)]
        for i, customer in enumerate(customers):
            call('create_customer', customer, f'{batch}-{i}')
        for i in range(sales):
            at = t + timedelta(days=i * days // sales, seconds=10 * (i + 1))
            store = rng.choice(stores)
            product, price = rng.choice(products)
            sale, item, payment = uuid4(), uuid4(), uuid4()
            qty = rng.randint(1, 3)
            amount = price * qty
            call('open_sale', sale, store, rng.choice(customers), at)
            call('add_sale_item', item, sale, product, qty, price, Decimal('0'), Decimal('0'))
            if i % 10 == 0:
                call('cancel_sale', sale, at + timedelta(seconds=1))
                counts['canceled'] += 1
                continue
            call('open_payment', payment, sale, amount, rng.choice(['PIX', 'CREDIT_CARD', 'DEBIT_CARD', 'CASH']), at)
            call('resolve_payment', payment, 'APPROVED', at + timedelta(seconds=1))
            call('complete_sale', sale, at + timedelta(seconds=2))
            counts['completed'] += 1
            if i % 5 == 0 or i % 7 == 0:
                returned = qty if i % 5 == 0 else 1
                ri = uuid4()
                call('accept_return', uuid4(), sale, at + timedelta(seconds=3), Jsonb([dict(return_item_id=str(ri), sale_item_id=str(item), quantity=returned)]))
                call('restock_return', uuid4(), ri, returned, at + timedelta(seconds=4))
                refund = uuid4()
                call('open_refund', refund, payment, price * returned, at + timedelta(seconds=4))
                call('resolve_refund', refund, 'COMPLETED', at + timedelta(seconds=5))
                counts['returned' if returned == qty else 'partial_returns'] += 1
    print(f'Committed batch={batch}; sales={sales}; seed={seed}; {counts}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sales', type=int, default=30)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--days', type=int, default=1)
    args = parser.parse_args()
    if not 1 <= args.days <= 365:
        parser.error('--days must be between 1 and 365')
    if not 1 <= args.sales <= 1000:
        parser.error('--sales must be between 1 and 1000')
    generate(args.sales, args.seed, args.days)
