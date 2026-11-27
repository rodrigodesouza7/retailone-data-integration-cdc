"""Validate the embedded Connect envelope without changing raw bytes."""
import json
from uuid import UUID
from decimal import Decimal
from base64 import b64decode

KEYS = dict(zip('stores products customers sales sale_items payments returns return_items refunds inventory_movements'.split(), 'store_id product_id customer_id sale_id sale_item_id payment_id return_id return_item_id refund_id movement_id'.split()))

def envelope(raw):
    obj = json.loads(raw)
    if not isinstance(obj, dict) or not isinstance(obj.get('schema'), dict) or not isinstance(obj.get('payload'), dict):
        raise ValueError('Invalid Connect envelope')
    return obj['schema'], obj['payload']

def decode_decimal(value, scale):
    return Decimal(int.from_bytes(b64decode(value, validate=True), 'big', signed=True)).scaleb(-int(scale))

def validate(topic, key, value):
    table = topic.removeprefix('retailone_v2.retail.')
    if table not in KEYS or topic != 'retailone_v2.retail.'+table:
        raise ValueError('Unexpected topic')
    pk = KEYS[table]
    ks, k = envelope(key)
    if ks.get('type') != 'struct' or set(k) != {pk} or not any(f.get('field') == pk and f.get('type') == 'string' for f in ks.get('fields', [])):
        raise ValueError('Invalid key schema')
    identity = str(UUID(k[pk]))
    if value is None:
        return identity, 'tombstone', None
    schema, p = envelope(value)
    if schema.get('type') != 'struct' or not {'op','source','before','after'} <= {f.get('field') for f in schema.get('fields', [])}:
        raise ValueError('Invalid value schema')
    source = p['source']
    if (source['db'], source['schema'], source['table']) != ('retail_oltp','retail',table):
        raise ValueError('Invalid source')
    op = p['op']
    if op not in ('r','c','u','d'):
        raise ValueError('Unsupported operation')
    before, after = p['before'], p['after']
    if op == 'd':
        if after is not None or not isinstance(before, dict) or before.get(pk) != identity:
            raise ValueError('Invalid delete')
    elif not isinstance(after, dict) or after.get(pk) != identity or (op in ('r','c') and before is not None):
        raise ValueError('Invalid row image')
    if source.get('lsn') is not None and type(source['lsn']) is not int:
        raise ValueError('Invalid LSN')
    return identity, op, p
