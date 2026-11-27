import sys,json
from pathlib import Path
from uuid import uuid4
from decimal import Decimal
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src'))
from retail_data.silver.normalize import decode,reduce_events

TOPIC='retailone_v2.retail.customers'
def fixture():
    key=str(uuid4()); fields=[{'field':'customer_id','type':'string','name':'io.debezium.data.Uuid'},{'field':'customer_code','type':'string'},{'field':'is_active','type':'boolean'}]
    k=json.dumps({'schema':{'type':'struct','fields':[fields[0]]},'payload':{'customer_id':key}}).encode()
    def event(op,lsn,active=True):
        row={'customer_id':key,'customer_code':'TEST','is_active':active}
        return json.dumps({'schema':{'type':'struct','fields':[{'field':'after','fields':fields},*({'field':f} for f in ['before','op','source'])]},'payload':{'op':op,'source':{'db':'retail_oltp','schema':'retail','table':'customers','lsn':lsn},'before':{'customer_id':key} if op=='d' else None,'after':None if op=='d' else row,'transaction':None if op=='r' else {'id':str(lsn),'total_order':1}}}).encode()
    return k,event

def test_lifecycle_and_republication():
    k,e=fixture(); c=e('c',2); u=e('u',3,False); d=e('d',4)
    state,versions=reduce_events(TOPIC,[(0,k,c),(1,k,u),(2,k,d),(3,k,None),(4,k,c)])
    assert not state and next(iter(versions.values()))[2]

def test_snapshot_update():
    k,e=fixture(); state,_=reduce_events(TOPIC,[(0,k,e('r',1)),(1,k,e('u',2,False))]); assert next(iter(state.values()))[-1] is False

def test_collision():
    k,e=fixture()
    with pytest.raises(ValueError,match='collision'): reduce_events(TOPIC,[(0,k,e('c',1)),(1,k,e('c',1,False))])

def test_decimal():
    f={'type':'bytes','name':'org.apache.kafka.connect.data.Decimal','parameters':{'scale':'2'}}
    assert decode(f,'/w==','numeric(14,2)',False)==Decimal('-0.01')
    with pytest.raises(ValueError): decode({**f,'parameters':{'scale':'3'}},'AQ==','numeric(14,2)',False)

def test_orphan():
    k,e=fixture()
    with pytest.raises(ValueError): reduce_events(TOPIC,[(0,k,None)])
