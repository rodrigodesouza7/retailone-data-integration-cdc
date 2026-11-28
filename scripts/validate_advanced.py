"""Explicit local demonstration: append synthetic data once, inject commit failure, recover."""
import argparse
import subprocess
import sys
import time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from retail_data.common.database import connect
from retail_data.common.identity import deployment
from retail_data.bronze.records import epoch


def run(name,*args,check=True):
    return subprocess.run([sys.executable,str(ROOT/'scripts'/name),*args],cwd=ROOT,check=check,text=True,stdout=subprocess.PIPE if not check else None,stderr=subprocess.STDOUT if not check else None)


def offsets(stream):
    from confluent_kafka import Consumer,TopicPartition
    with connect('analytics','transform') as db:
        rows=db.execute('SELECT topic,partition_id,next_offset FROM bronze.checkpoints WHERE stream_epoch=%s',(stream,)).fetchall()
    c=Consumer({'bootstrap.servers':'localhost:9092','broker.address.family':'v4','group.id':'retailone-bronze-v1','enable.auto.commit':False})
    try:
        return [(topic,offset,c.committed([TopicPartition(topic,part)],timeout=10)[0].offset,c.get_watermark_offsets(TopicPartition(topic,part),timeout=10)[1]) for topic,part,offset in rows]
    finally: c.close()


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--append-demo',action='store_true',required=True); p.parse_args()
    _,kafka=deployment(); stream=epoch(kafka)
    before=offsets(stream)
    if len(before)!=11 or any(db!=committed or db!=high for _,db,committed,high in before):
        raise RuntimeError('Start with all 11 checkpoints caught up; no data appended')
    run('generate_retail.py','--sales','60','--days','30','--seed','2026')
    deadline=time.monotonic()+120
    while not any(high>db for _,db,_,high in offsets(stream)):
        if time.monotonic()>deadline: raise RuntimeError('CDC not observed; demo already appended, do not repeat blindly')
        time.sleep(2)
    result=run('ingest_bronze.py','--simulate-commit-failure',check=False)
    print(result.stdout)
    if result.returncode==0 or 'Injected failure after durable DB checkpoint' not in result.stdout:
        raise RuntimeError('Expected failure not observed')
    if not any(db>committed for _,db,committed,_ in offsets(stream)):
        raise RuntimeError('Expected durable checkpoint ahead of Kafka not observed')
    run('run_analytics.py')
    if any(db!=committed or db!=high for _,db,committed,high in offsets(stream)):
        raise RuntimeError('Offsets not reconciled; check CDC catch-up before repeating')
    with connect('analytics','readonly') as db:
        days=db.execute('SELECT count(DISTINCT sale_date) FROM gold.fct_sales').fetchone()[0]
        if days<2: raise RuntimeError('Multiday demonstration failed')
    print(f'ADVANCED DEMO: PASS; distinct sale dates={days}')
if __name__=='__main__': main()
