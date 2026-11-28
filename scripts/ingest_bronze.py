"""Bounded catch-up; one operator, one partition at a time."""
import argparse,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from retail_data.bronze.records import PREFIX,epoch
from retail_data.bronze.store import persist
from retail_data.common.identity import deployment
from retail_data.cdc.events import KEYS
from retail_data.common.config import load_settings

def main():
    from confluent_kafka import Consumer,TopicPartition
    import psycopg
    p=argparse.ArgumentParser(); p.add_argument('--bootstrap',action='store_true'); p.add_argument('--simulate-commit-failure',action='store_true'); args=p.parse_args()
    source, expected_kafka = deployment()
    c=Consumer({'bootstrap.servers':'localhost:9092','broker.address.family':'v4','group.id':'retailone-bronze-v1','enable.auto.commit':False,'enable.auto.offset.store':False,'auto.offset.reset':'error'})
    s=load_settings('analytics','ingest')
    try:
        md=c.list_topics(timeout=15)
        if md.cluster_id != expected_kafka: raise RuntimeError("Kafka identity changed")
        stream=epoch(md.cluster_id)
        topics=[PREFIX+'.retail.'+t for t in KEYS]+[PREFIX+'.transaction']
        with psycopg.connect(host=s.host,port=s.port,dbname=s.dbname,user=s.user,password=s.password,autocommit=True,connect_timeout=5) as db:
            if not db.execute('SELECT pg_try_advisory_lock(723891,5)').fetchone()[0]: raise RuntimeError('Another Bronze ingestion is active')
            for topic in topics:
                if topic not in md.topics or md.topics[topic].error or set(md.topics[topic].partitions)!={0}: raise RuntimeError('Missing or incompatible topic: '+topic)
                tp=TopicPartition(topic,0); low,high=c.get_watermark_offsets(tp,timeout=15,cached=False)
                row=db.execute('SELECT next_offset FROM bronze.checkpoints WHERE stream_epoch=%s AND topic=%s AND partition_id=0',(stream,topic)).fetchone()
                committed=c.committed([tp],timeout=15)[0]
                if committed.error: raise RuntimeError(str(committed.error))
                if row is None and (not args.bootstrap or low!=0 or committed.offset>=0): raise RuntimeError('Explicit clean bootstrap required')
                start=row[0] if row else 0
                if not low<=start<=high or committed.offset>start: raise RuntimeError('Offset reconciliation failed')
                c.assign([TopicPartition(topic,0,start)])
                while start<high:
                    batch=[]; deadline=time.monotonic()+30
                    while len(batch)<100 and time.monotonic()<deadline:
                        msg=c.poll(1)
                        if msg is None:
                            if batch: break
                            continue
                        if msg.error(): raise RuntimeError(str(msg.error()))
                        if msg.offset()>=high: break
                        batch.append(msg)
                        if msg.offset()==high-1: break
                    if not batch: raise RuntimeError('Unable to reach bounded offset; inspect retention/gaps')
                    start,blocked=persist(db,stream,topic,start,batch,source=source)
                    if blocked: raise RuntimeError('Invalid event persisted; checkpoint blocked')
                    if args.simulate_commit_failure: raise RuntimeError('Injected failure after durable DB checkpoint, before Kafka commit')
                    result=c.commit(offsets=[TopicPartition(topic,0,start)],asynchronous=False)
                    if not result or any(x.error for x in result): raise RuntimeError('Kafka commit failed')
                # Repair a lagging Kafka commit even if no new data arrived.
                if row is not None or high>0:
                    result=c.commit(offsets=[TopicPartition(topic,0,start)],asynchronous=False)
                    if not result or any(x.error for x in result): raise RuntimeError('Kafka commit failed')
                print(f'{topic}: next_offset={start} PASS')
        print('BRONZE CATCH-UP: PASS')
    finally: c.close()
if __name__=='__main__': main()
