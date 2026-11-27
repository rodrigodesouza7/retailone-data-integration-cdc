import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src'))
from retail_data.bronze.records import epoch,b64,record
class Msg:
    def topic(self): return 'retailone_v2.retail.customers'
    def key(self): return b'{}'
    def value(self): return None
    def headers(self): return [('x',None),('x',b'')]
    def timestamp(self): return (0,-1)
def test_epoch():
    assert epoch('a')==epoch('a') and epoch('a')!=epoch('b')
def test_null_and_empty():
    assert b64(None) is None and b64(b'')==''
def test_invalid_evidence():
    r=record(Msg()); assert r[2]==[['x',None],['x','']] and r[-2:] == ('invalid','INVALID_ENVELOPE')
