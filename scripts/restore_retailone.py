"""Restore the verified commercial snapshot into empty RetailOne tables."""
import argparse, base64, hashlib, json, zipfile
from decimal import Decimal
from datetime import datetime
from uuid import UUID
from pathlib import Path
ORDER={'stores':('store_id',2),'products':('product_id',10),'customers':('customer_id',10),'sales':('sale_id',30),'sale_items':('sale_item_id',30),'payments':('payment_id',27),'returns':('return_id',7),'return_items':('return_item_id',7),'refunds':('refund_id',7),'inventory_movements':('movement_id',54)}
def require(ok, message):
    if not ok: raise ValueError(message)
def decode(f,v):
    if v is None: return None
    name=f.get('name')
    if name=='org.apache.kafka.connect.data.Decimal': return Decimal(int.from_bytes(base64.b64decode(v,validate=True),'big',signed=True)).scaleb(-int(f['parameters']['scale']))
    if name=='io.debezium.time.ZonedTimestamp': return datetime.fromisoformat(v.replace('Z','+00:00'))
    if name=='io.debezium.data.Uuid': return UUID(v)
    require(name is None and f['type'] in ('string','boolean','int32','int64'),'Unsupported field')
    return v
def load(path):
    result={}
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None,'ZIP integrity failure')
        manifest=json.loads(z.read('manifest.json'))
        require(set(manifest)=={'retailone.retail.'+t for t in ORDER}|{'retailone.transaction'},'Unexpected topics')
        for topic,meta in manifest.items():
            raw=z.read(topic+'.jsonl'); require(hashlib.sha256(raw).hexdigest()==meta['sha256'],'Checksum failure')
            records=[json.loads(l) for l in raw.splitlines()]; require(len(records)==meta['records']==meta['end_offset_exclusive'] and meta['first_offset']==0,'Count mismatch')
            for i,r in enumerate(records): require((r['topic'],r['partition'],r['offset'])==(topic,0,i),'Transport identity mismatch')
            if topic=='retailone.transaction': require(len(records)==24,'Transaction count'); continue
            table=topic.rsplit('.',1)[1]; pk,count=ORDER[table]; state={}; snapshot={}
            for r in records:
                key=UUID(json.loads(base64.b64decode(r['key_b64']))['payload'][pk])
                if r['value_b64'] is None:
                    require(key not in state,'Unexpected tombstone'); continue
                event=json.loads(base64.b64decode(r['value_b64'])); p=event['payload']; op=p['op']; require(p['source']['table']==table and p['source']['schema']=='retail','Source mismatch')
                if op=='d': require(key in state,'Unknown delete'); del state[key]; continue
                require(op in ('r','c','u'),'Unknown operation'); require((key in state)==(op=='u'),'Unexpected key lifecycle')
                fields=next(f['fields'] for f in event['schema']['fields'] if f['field']=='after'); require(set(p['after'])=={f['field'] for f in fields},'Schema mismatch')
                row={f['field']:decode(f,p['after'][f['field']]) for f in fields}; require(row[pk]==key,'Key mismatch'); state[key]=row
                if op=='r': snapshot[key]=row
            require(len(state)==count and state==snapshot,'Final state differs from original snapshot'); result[table]=state
            print(f'{table}: {count} rows verified')
    return result
def main():
    p=argparse.ArgumentParser(); p.add_argument('backup',type=Path); p.add_argument('--apply',action='store_true'); p.add_argument('--expected-cluster'); a=p.parse_args(); rows=load(a.backup)
    if not a.apply: print('OFFLINE VALIDATION PASS'); return
    require(a.expected_cluster,'Expected cluster required')
    import sys
    sys.path.insert(0,str(Path.cwd()/'scripts'))
    import migrate
    from psycopg import sql
    with migrate.connect('oltp') as conn:
        cluster=migrate.identity(conn,'oltp',a.expected_cluster)
        require(str(cluster)!='7712214592623702053','Refusing original cluster')
        with conn.transaction():
            conn.execute('SET LOCAL ROLE oltp_owner')
            for table in ORDER:
                ident=sql.Identifier('retail',table); conn.execute(sql.SQL('LOCK TABLE {} IN ACCESS EXCLUSIVE MODE').format(ident)); require(conn.execute(sql.SQL('SELECT count(*) FROM {}').format(ident)).fetchone()[0]==0,'Nonempty table: '+table)
            for table in ORDER:
                state=rows[table]
                ident=sql.Identifier('retail',table); cols=list(next(iter(state.values())))
                q=sql.SQL('INSERT INTO {} ({}) VALUES ({})').format(ident,sql.SQL(',').join(map(sql.Identifier,cols)),sql.SQL(',').join(sql.Placeholder() for _ in cols))
                with conn.cursor() as cur: cur.executemany(q,[tuple(r[c] for c in cols) for r in state.values()])
                actual=conn.execute(sql.SQL('SELECT {} FROM {}').format(sql.SQL(',').join(map(sql.Identifier,cols)),ident)).fetchall(); require({r[cols.index(ORDER[table][0])]:dict(zip(cols,r)) for r in actual}==state,'Readback mismatch: '+table)
            print('184 rows reconciled before commit')
    print('RESTORE COMMITTED')
if __name__=='__main__': main()
