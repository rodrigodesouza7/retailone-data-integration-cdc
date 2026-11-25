import hashlib
import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
import migrate as m

def test_discovery(tmp_path):
    raw=b'CREATE TABLE retail.x(id int);'
    (tmp_path/'002_second.sql').write_bytes(raw)
    (tmp_path/'001_first.sql').write_bytes(raw)
    items=m.discover(tmp_path)
    assert [x.version for x in items]==[1,2]
    assert items[0].checksum==hashlib.sha256(raw).hexdigest()
    assert m.pending(items,[(1,items[0].filename,items[0].checksum)])==items[1:]
    with pytest.raises(m.MigrationError): m.pending(items,[(1,items[0].filename,'bad')])
    with pytest.raises(m.MigrationError): m.pending([],[(1,items[0].filename,items[0].checksum)])
    (tmp_path/'001_duplicate.sql').write_bytes(raw)
    with pytest.raises(m.MigrationError): m.discover(tmp_path)

@pytest.mark.parametrize('source',['COMMIT;','CREATE TABLE x(i int); ROLLBACK;','BEGIN;','END;','SET ROLE admin;','CREATE INDEX CONCURRENTLY x ON t(i);','\\i x','-- empty','CREATE TABLE x(i int); /* unclosed'])
def test_rejected(source):
    with pytest.raises(m.MigrationError): m.split_sql(source)

def test_dollar_body():
    assert len(m.split_sql("CREATE FUNCTION retail.f() RETURNS int LANGUAGE plpgsql AS $$ BEGIN RETURN 1; END; $$; /* a /* b */ c */ CREATE TABLE retail.t(i int);"))==2
