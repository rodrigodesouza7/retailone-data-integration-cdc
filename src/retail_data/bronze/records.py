import json
import hashlib
from base64 import b64encode
from datetime import datetime, timezone
from uuid import UUID, uuid5, NAMESPACE_URL
from retail_data.cdc.events import validate, envelope

PREFIX = 'retailone_v2'
SOURCE = uuid5(NAMESPACE_URL, 'retailone:postgres:7712956258266644518')
def epoch(cluster):
    if not cluster:
        raise ValueError('Missing Kafka cluster identity')
    return uuid5(NAMESPACE_URL, 'retailone:kafka:'+cluster+':'+PREFIX)

def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()

def b64(value):
    return None if value is None else b64encode(value).decode('ascii')

def record(msg):
    key, value = msg.key(), msg.value()
    headers = [[k,b64(v)] for k,v in (msg.headers() or [])]
    kind, ms = msg.timestamp()
    stamp = None if ms < 0 else datetime.fromtimestamp(ms/1000, timezone.utc)
    digest = hashlib.sha256(canonical([b64(key),b64(value),headers,kind,ms])).digest()
    status, error, schema_hash = 'valid', None, None
    try:
        if msg.topic() == PREFIX+'.transaction':
            ks,k = envelope(key); vs,p = envelope(value)
            if p['status'] not in ('BEGIN','END') or not isinstance(p['id'],str) or k['id'] != p['id']:
                raise ValueError('Invalid transaction metadata')
        else:
            validate(msg.topic(),key,value)
        if value is None:
            status = 'tombstone'
        else:
            schema_hash = hashlib.sha256(canonical(envelope(value)[0])).digest()
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
        status,error = 'invalid','INVALID_ENVELOPE'
    return (key,value,headers,stamp,kind,digest,schema_hash,status,error)
