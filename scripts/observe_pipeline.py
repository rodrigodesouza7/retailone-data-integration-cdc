"""Read-only offset distance and observed ingestion delay, not end-to-end SLA."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from retail_data.common.database import connect
from retail_data.common.identity import deployment
from retail_data.bronze.records import epoch
from confluent_kafka import Consumer,TopicPartition

def main():
    _,kafka=deployment(); stream=epoch(kafka)
    c=Consumer({'bootstrap.servers':'localhost:9092','broker.address.family':'v4','group.id':'retailone-observe','enable.auto.commit':False})
    try:
        with connect('analytics','transform') as db:
            rows=db.execute('SELECT topic,partition_id,next_offset FROM bronze.checkpoints WHERE stream_epoch=%s',(stream,)).fetchall()
            metrics=[]
            for topic,part,offset in rows:
                low,high=c.get_watermark_offsets(TopicPartition(topic,part),timeout=15,cached=False)
                metrics.append(dict(topic=topic,partition=part,checkpoint=offset,low=low,high=high,offset_distance=high-offset,within_retention=low<=offset<=high))
            delay=db.execute('SELECT percentile_cont(ARRAY[0.5,0.95]) WITHIN GROUP (ORDER BY extract(epoch from ingested_at-kafka_timestamp)::double precision) FROM bronze.events WHERE stream_epoch=%s AND kafka_timestamp IS NOT NULL',(stream,)).fetchone()[0]
            with connect('oltp','admin') as oltp:
                slots=oltp.execute("SELECT slot_name,active,pg_wal_lsn_diff(pg_current_wal_lsn(),restart_lsn)::bigint FROM pg_replication_slots WHERE slot_name='retailone_cdc_v2'").fetchall()
            if not all(m['within_retention'] for m in metrics): raise RuntimeError('Checkpoint outside retention')
            print(json.dumps(dict(topics=metrics,observed_ingestion_delay_p50_p95_seconds=delay,wal_slots=[dict(name=n,active=a,retained_bytes=b) for n,a,b in slots])))
    finally: c.close()
if __name__=='__main__': main()
