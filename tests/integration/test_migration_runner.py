"""Opt-in integration tests: disposable Docker containers, never project databases."""
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
import migrate as m
pytestmark = pytest.mark.skipif(os.getenv('RETAIL_MIGRATION_INTEGRATION')!='1',reason='Explicit opt-in required')
IMAGE='postgres@sha256:4b7183ac05f8ef417db21fd72d71047a4238340c261d3cc3ddb6d579ab5071ae'

@pytest.fixture(params=['oltp','analytics'])
def sandbox(request):
    import psycopg
    from psycopg import sql
    target=request.param; db,admin,_=m.TARGETS[target]
    name='retail-migration-test-'+secrets.token_hex(8)
    password=secrets.token_hex(32)
    env=dict(os.environ,POSTGRES_PASSWORD=password)
    try:
        subprocess.run(['docker','run','-d','--name',name,'--memory','512m','-p','127.0.0.1::5432','-e','POSTGRES_PASSWORD','-e',f'POSTGRES_USER={admin}','-e',f'POSTGRES_DB={db}',IMAGE],env=env,check=True,capture_output=True)
        port=int(subprocess.check_output(['docker','port',name,'5432/tcp'],text=True).strip().split(':')[-1])
        kwargs=dict(host='127.0.0.1',port=port,dbname=db,user=admin,password=password,autocommit=True,connect_timeout=2)
        for _ in range(60):
            try: conn=psycopg.connect(**kwargs); break
            except psycopg.OperationalError: time.sleep(1)
        else: pytest.fail('Disposable PostgreSQL not ready')
        with conn:
            owner=target+'_owner'; schema='retail' if target=='oltp' else 'bronze'
            conn.execute(sql.SQL('CREATE ROLE {} NOLOGIN').format(sql.Identifier(owner)))
            conn.execute(sql.SQL('CREATE SCHEMA {} AUTHORIZATION {}').format(sql.Identifier(schema),sql.Identifier(owner)))
            yield conn,kwargs,target,schema,owner
    finally:
        subprocess.run(['docker','rm','-f','-v',name],capture_output=True)


def test_lifecycle(sandbox,tmp_path):
    import psycopg
    conn,kwargs,target,schema,owner=sandbox
    admin=m.TARGETS[target][1]; cluster=m.identity(conn,target)
    with pytest.raises(m.MigrationError): m.run(conn,target,[],False,'0')
    other='analytics' if target=='oltp' else 'oltp'
    with pytest.raises(m.MigrationError): m.run(conn,other,[],False)
    m.run(conn,target,[],False,cluster)
    assert m.history(conn,admin) is None
    first=tmp_path/'001_probe.sql'; first.write_text(f'CREATE TABLE {schema}.probe(id integer PRIMARY KEY);')
    migrations=m.discover(tmp_path)
    m.run(conn,target,migrations,True,cluster)
    assert len(m.history(conn,admin))==1
    assert conn.execute('SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid=%s::regclass',(f'{schema}.probe',)).fetchone()[0]==owner
    m.run(conn,target,migrations,True,cluster)
    assert len(m.history(conn,admin))==1
    assert not conn.execute("SELECT has_schema_privilege(%s,'migration_meta','USAGE')",(owner,)).fetchone()[0]
    first.write_text(first.read_text()+'\n-- changed')
    with pytest.raises(m.MigrationError): m.run(conn,target,m.discover(tmp_path),True,cluster)
    with pytest.raises(m.MigrationError): m.run(conn,target,[],True,cluster)
    first.write_text(f'CREATE TABLE {schema}.probe(id integer PRIMARY KEY);')
    (tmp_path/'002_failure.sql').write_text(f'CREATE TABLE {schema}.rollback_probe(id int); INSERT INTO {schema}.missing VALUES (1);')
    with pytest.raises(psycopg.Error): m.run(conn,target,m.discover(tmp_path),True,cluster)
    assert conn.execute('SELECT to_regclass(%s)',(f'{schema}.rollback_probe',)).fetchone()[0] is None
    assert len(m.history(conn,admin))==1
    m.acquire(conn)
    try:
        with psycopg.connect(**kwargs) as second:
            with pytest.raises(m.MigrationError,match='timeout'): m.run(second,target,migrations,False,cluster,timeout=.2)
    finally: conn.execute('SELECT pg_advisory_unlock(%s,%s)',m.LOCK)
