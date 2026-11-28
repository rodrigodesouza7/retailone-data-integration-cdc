"""Atomic bounded rebuild and independent OLTP reconciliation."""
import argparse,sys
from pathlib import Path
from uuid import uuid4
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from retail_data.common.database import connect
from retail_data.bronze.records import PREFIX, epoch
from retail_data.common.identity import deployment
from retail_data.silver.model import COLUMNS
from retail_data.silver.normalize import reduce_events, require


def main():
    from psycopg import sql
    from psycopg.types.json import Jsonb
    p=argparse.ArgumentParser(); p.add_argument('--replay',action='store_true'); a=p.parse_args()
    source, kafka = deployment()
    stream=epoch(kafka); run=uuid4()
    with connect('analytics','transform') as db, connect('oltp','readonly') as oltp:
        # connect() already started a transaction; restart before isolation setting.
        db.rollback(); oltp.rollback()
        db.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
        oltp.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
        require(db.execute('SELECT pg_try_advisory_xact_lock(723891,6)').fetchone()[0],'Silver busy')
        bounds=dict(db.execute('SELECT topic,next_offset FROM bronze.checkpoints WHERE stream_epoch=%s AND partition_id=0',(stream,)).fetchall())
        require(set(bounds)=={PREFIX+'.retail.'+t for t in COLUMNS}|{PREFIX+'.transaction'},'Incomplete checkpoints')
        require(db.execute('SELECT count(*) FROM bronze.events WHERE stream_epoch=%s AND (source_epoch<>%s OR partition_id<>0 OR parse_status=\'invalid\')',(stream,source)).fetchone()[0]==0,'Invalid source or event')
        states={}; lineage=[]
        for table,cols in COLUMNS.items():
            topic=PREFIX+'.retail.'+table
            records=db.execute('SELECT kafka_offset,key_bytes,value_bytes FROM bronze.events WHERE stream_epoch=%s AND topic=%s AND partition_id=0 AND kafka_offset<%s ORDER BY kafka_offset',(stream,topic,bounds[topic])).fetchall()
            require(all(0 <= r[0] < bounds[topic] for r in records),'Invalid Bronze offset')
            # Kafka offsets may contain legitimate gaps; OLTP reconciliation is independent.
            require(all(a[0] < b[0] for a,b in zip(records,records[1:])),'Unordered Bronze history')
            state,versions=reduce_events(topic,records); states[table]=state
            names=sql.SQL(',').join(sql.Identifier(c[0]) for c in cols)
            actual=oltp.execute(sql.SQL('SELECT {} FROM {}').format(names,sql.Identifier('retail',table))).fetchall()
            require({r[0]:r for r in actual}==state,'OLTP reconciliation failed: '+table)
            lineage.extend((source,stream,topic,k,v[1],v[2],v[0][1]) for k,v in versions.items())
            print(f'{table}: {len(state)} rows reconciled PASS')
        # Replay is isolated in memory and compares existing materialization.
        if not a.replay:
            for table in reversed(COLUMNS): db.execute(sql.SQL('DELETE FROM {}').format(sql.Identifier('silver',table)))
            db.execute('DELETE FROM silver.lineage')
            for table,cols in COLUMNS.items():
                q=sql.SQL('INSERT INTO {} ({}) VALUES ({})').format(sql.Identifier('silver',table),sql.SQL(',').join(sql.Identifier(c[0]) for c in cols),sql.SQL(',').join(sql.Placeholder() for c in cols))
                with db.cursor() as cur: cur.executemany(q,list(states[table].values()))
            with db.cursor() as cur: cur.executemany('INSERT INTO silver.lineage VALUES (%s,%s,%s,%s,%s,%s,%s)',lineage)
        for table,cols in COLUMNS.items():
            actual=db.execute(sql.SQL('SELECT {} FROM {}').format(sql.SQL(',').join(sql.Identifier(c[0]) for c in cols),sql.Identifier('silver',table))).fetchall()
            require({r[0]:r for r in actual}==states[table],'Silver readback mismatch: '+table)
        require(set(db.execute('SELECT source_epoch,stream_epoch,topic,entity_id,kafka_offset,deleted,source_lsn FROM silver.lineage').fetchall())==set(lineage),'Lineage mismatch')
        db.execute('INSERT INTO silver.runs(run_id,source_epoch,stream_epoch,bounds,version,mode) VALUES (%s,%s,%s,%s,%s,%s)',(run,source,stream,Jsonb(bounds),'1','replay' if a.replay else 'build'))
    print(f'SILVER {"REPLAY" if a.replay else "BUILD"}: PASS; run={run}')

if __name__=='__main__': main()
