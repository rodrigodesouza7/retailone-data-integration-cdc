"""Strict typed normalization for the approved source schema."""
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID
from retail_data.cdc.events import validate, envelope, decode_decimal
from .model import COLUMNS


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def decode(field, value, typ, nullable):
    logical = field.get('name')
    expected = {'uuid': ('string','io.debezium.data.Uuid'),
                'text': ('string',None), 'boolean': ('boolean',None),
                'integer': ('int32',None),
                'numeric(14,2)': ('bytes','org.apache.kafka.connect.data.Decimal'),
                'timestamptz': ('string','io.debezium.time.ZonedTimestamp')}[typ]
    require((field['type'],logical)==expected,'Incompatible field type')
    if typ=='numeric(14,2)':
        require(str(field['parameters']['scale'])=='2','Incompatible scale')
    if value is None:
        require(nullable,'Unexpected null')
        return None
    if typ=='uuid': return UUID(value)
    if typ=='numeric(14,2)':
        result=decode_decimal(value,2)
        require(abs(result)<=Decimal('999999999999.99'),'Decimal overflow')
        return result
    if typ=='timestamptz':
        result=datetime.fromisoformat(value.replace('Z','+00:00'))
        require(result.tzinfo is not None,'Naive timestamp')
        return result.astimezone(timezone.utc)
    require(type(value)=={'text':str,'boolean':bool,'integer':int}[typ],'Invalid primitive')
    require(value!='__debezium_unavailable_value','Unavailable TOAST')
    return value


def reduce_events(topic, records, on_change=None):
    """Rebuild one topic from offset zero; retain deletes and reject ambiguity."""
    table=topic.rsplit('.',1)[1]; state={}; versions={}; seen={}
    for offset,key,value in records:
        identity,op,p=validate(topic,key,value); identity=UUID(identity)
        if op=='tombstone':
            require(identity in versions and versions[identity][2],'Orphan tombstone')
            continue
        source=p['source']; lsn=source.get('lsn'); tx=p.get('transaction')
        require(type(lsn) is int and lsn>=0,'Missing LSN')
        row=None
        if op!='d':
            fields=next(f['fields'] for f in envelope(value)[0]['fields'] if f['field']=='after')
            fields={f['field']:f for f in fields}; image=p['after']
            required={c[0] for c in COLUMNS[table]}
            require(set(fields)==set(image) and required<=set(fields),'Schema drift')
            require(all(fields[n].get('optional') is True for n in set(fields)-required),'Required new field')
            row=tuple(decode(fields[n],image[n],t,z) for n,t,z in COLUMNS[table])
        if op=='r':
            semantic=('snapshot',identity,lsn)
            position=(0,lsn,0)
        else:
            require(isinstance(tx,dict) and isinstance(tx.get('id'),str) and type(tx.get('total_order')) is int and tx['total_order']>0,'Missing transaction identity')
            semantic=(tx['id'],tx['total_order'],lsn)
            position=(1,lsn,tx['total_order'])
        fingerprint=(identity,op,row)
        if semantic in seen:
            require(seen[semantic]==fingerprint,'Semantic identity collision')
            continue
        seen[semantic]=fingerprint
        previous=versions.get(identity)
        if previous:
            if position<previous[0]: continue
            require(position!=previous[0],'Ambiguous source order')
        require(op!='r' or previous is None,'Unexpected snapshot')
        require(op not in ('u','d') or identity in state,'Missing prior row')
        require(op!='c' or identity not in state,'Duplicate create')
        if on_change is not None and (op=='d' or state.get(identity)!=row):
            on_change(identity, op, row, offset, p)
        if op=='d': state.pop(identity)
        else: state[identity]=row
        versions[identity]=(position,offset,op=='d')
    return state,versions
