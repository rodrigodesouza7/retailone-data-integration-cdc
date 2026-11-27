"""Integrated local acceptance: snapshot keys, live CDC, restart recovery."""
import sys
import subprocess
import time
from pathlib import Path
from uuid import uuid4
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from retail_data.cdc.events import KEYS
from retail_data.cdc.consumer import consumer, bounds, scan
from retail_data.common.config import load_settings
from register_cdc_connector import wait_running
import psycopg

COMPOSE=['docker','compose','-f','compose.yaml','-f','compose.cdc.yaml']
TOPIC='retailone_v2.retail.customers'

def check(condition, message):
    if not condition:
        raise RuntimeError(message)

def connect(role):
    s=load_settings('oltp',role)
    return psycopg.connect(host=s.host,port=s.port,dbname=s.dbname,user=s.user,password=s.password,autocommit=True)

def audit(c):
    with connect('readonly') as db:
        for table, pk in KEYS.items():
            topic='retailone_v2.retail.'+table
            low, high=bounds(c,topic)
            check(low==0,'Retention gap: '+topic)
            state={}
            snapshots=set()
            for msg,(identity,op,p) in scan(c,topic,low,high):
                if op=='r': snapshots.add(identity)
                if op=='d': state.pop(identity,None)
                elif op!='tombstone': state[identity]=p['after']
            expected={str(r[0]) for r in db.execute(f'SELECT {pk} FROM retail.{table}')}
            check(set(state)==expected,'Key reconciliation failed: '+table)
            print(f'{table}: {len(snapshots)} snapshot keys; {len(state)} current keys PASS',flush=True)

def wait_events(c,start,identity,expected):
    deadline=time.monotonic()+120
    while time.monotonic()<deadline:
        _,end=bounds(c,TOPIC)
        found=[(op,p) for _,(key,op,p) in scan(c,TOPIC,start,end) if key==identity]
        ops=[op for op,_ in found]
        if ops==expected:
            return found
        check(ops==expected[:len(ops)],'Unexpected operations: '+str(ops))
        time.sleep(2)
    raise RuntimeError('CDC event timeout')

def live(c):
    identity=str(uuid4()); code='CDC-'+identity
    _,start=bounds(c,TOPIC)
    with connect('admin') as db:
        try:
            db.execute('INSERT INTO retail.customers(customer_id,customer_code,is_active) VALUES (%s,%s,true)',(identity,code))
            found=wait_events(c,start,identity,['c'])
            check(found[0][1]['after']['is_active'] is True,'INSERT state')
            subprocess.run(COMPOSE+['stop','kafka-connect'],cwd=ROOT,check=True,timeout=90)
            try:
                db.execute('UPDATE retail.customers SET is_active=false WHERE customer_id=%s',(identity,))
            finally:
                subprocess.run(COMPOSE+['up','-d','--no-deps','kafka-connect'],cwd=ROOT,check=True,timeout=120)
            wait_running()
            found=wait_events(c,start,identity,['c','u'])
            check(found[1][1]['after']['is_active'] is False,'UPDATE state')
            db.execute('DELETE FROM retail.customers WHERE customer_id=%s',(identity,))
            wait_events(c,start,identity,['c','u','d','tombstone'])
            print('INSERT / UPDATE during downtime / DELETE / tombstone PASS')
        finally:
            db.execute('DELETE FROM retail.customers WHERE customer_id=%s',(identity,))

def main():
    wait_running()
    c=consumer()
    try:
        audit(c)
        live(c)
        audit(c)
    finally:
        c.close()
    print('PHASE 4 LOCAL CDC ACCEPTANCE: PASS')

if __name__=='__main__': main()
