import json,sys
from pathlib import Path
from uuid import uuid4
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from build_history import history
from test_silver import fixture,TOPIC

def event(e,op,lsn,active=True,extra=None):
    obj=json.loads(e(op,lsn,active)); obj['payload']['source']['ts_ms']=1000*lsn
    if extra:
        obj['schema']['fields'][0]['fields'].append(extra)
        obj['payload']['after'][extra['field']]=None
    return json.dumps(obj).encode()

def test_history_replay():
    k,e=fixture(); stream=uuid4(); c=event(e,'c',1); u=event(e,'u',2,False)
    records=[(0,k,c),(1,k,u),(2,k,c)]
    rows=history(TOPIC,records,stream)
    assert len(rows)==2 and rows[0]['valid_to']==rows[1]['valid_from'] and rows[1]['valid_to'] is None
    assert rows==history(TOPIC,records,stream)

def test_optional_addition():
    k,e=fixture(); rows=history(TOPIC,[(0,k,event(e,'c',1,extra={'field':'new','type':'string','optional':True}))],uuid4())
    assert len(rows)==1 and 'new' not in rows[0]['attributes']

def test_required_addition_rejected():
    k,e=fixture()
    with pytest.raises(ValueError,match='Required new field'):
        history(TOPIC,[(0,k,event(e,'c',1,extra={'field':'new','type':'string','optional':False}))],uuid4())

def test_delete_closes():
    k,e=fixture(); rows=history(TOPIC,[(0,k,event(e,'c',1)),(1,k,event(e,'d',2)),(2,k,None)],uuid4())
    assert len(rows)==1 and rows[0]['valid_to'] is not None
