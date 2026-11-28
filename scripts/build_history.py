"""Bounded CDC-observed dimension history; never infer pre-snapshot history."""
import sys
from pathlib import Path
from uuid import uuid5
from datetime import datetime, timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from retail_data.common.database import connect
from retail_data.common.identity import deployment
from retail_data.bronze.records import PREFIX,epoch
from retail_data.silver.normalize import reduce_events
from retail_data.silver.model import COLUMNS

def history(topic, records, stream):
    versions=[]; active={}
    def change(key,op,row,offset,p):
        # Source timestamp is CDC observation/commit time, not business effective time.
        ms=p['source'].get('ts_ms') or p.get('ts_ms')
        if type(ms) is not int or ms<=0: raise ValueError('Missing CDC timestamp')
        at=datetime.fromtimestamp(ms/1000,timezone.utc)
        prior=active.pop(key,None)
        if prior is not None:
            if at<prior['valid_from']: raise ValueError('CDC timestamp regression')
            prior['valid_to']=at
        if op!='d':
            v=dict(version_id=str(uuid5(stream,f'{topic}:{key}:{offset}')),entity_id=str(key),valid_from=at,valid_to=None,offset=offset,attributes=dict(zip((c[0] for c in COLUMNS[topic.rsplit('.',1)[1]]),row)))
            versions.append(v); active[key]=v
    reduce_events(topic,records,on_change=change)
    return versions

def main():
    from psycopg.types.json import Jsonb
    import json
    source,kafka=deployment(); stream=epoch(kafka)
    with connect('analytics','transform') as db:
        db.rollback(); db.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
        if not db.execute('SELECT pg_try_advisory_xact_lock(723891,9)').fetchone()[0]: raise RuntimeError('History busy')
        db.execute('DELETE FROM silver.dimension_history WHERE stream_epoch=%s',(stream,))
        for table in ('products','stores','customers'):
            topic=PREFIX+'.retail.'+table
            bound=db.execute('SELECT next_offset FROM bronze.checkpoints WHERE stream_epoch=%s AND topic=%s AND partition_id=0',(stream,topic)).fetchone()[0]
            records=db.execute('SELECT kafka_offset,key_bytes,value_bytes FROM bronze.events WHERE stream_epoch=%s AND topic=%s AND partition_id=0 AND kafka_offset<%s ORDER BY kafka_offset',(stream,topic,bound)).fetchall()
            rows=history(topic,records,stream)
            with db.cursor() as cur:
                cur.executemany('INSERT INTO silver.dimension_history VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)',[(v['version_id'],source,stream,table,v['entity_id'],v['valid_from'],v['valid_to'],v['offset'],Jsonb(v['attributes'],dumps=lambda x:json.dumps(x,default=str))) for v in rows])
            print(f'{table}: {len(rows)} historical versions')
        print('DIMENSION HISTORY: PASS')
if __name__=='__main__': main()
