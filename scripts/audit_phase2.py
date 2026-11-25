"""Read-only local infrastructure and candidate Git secret audit."""
import subprocess
import sys
from pathlib import Path
from dotenv import dotenv_values
import psycopg
ROOT=Path(__file__).resolve().parents[1]
def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT)
def require(ok,label):
    if not ok: raise ValueError(label)
    print(label+': PASS')
def main():
    env=dotenv_values(ROOT/'.env',interpolate=False)
    example=dotenv_values(ROOT/'.env.example',interpolate=False)
    secrets=[v for k,v in env.items() if k.endswith('_PASSWORD')]
    require(len(env)==27 and env.keys()==example.keys(),'Environment keys')
    require(len(secrets)==8 and all(v and len(v)==64 and all(c in '0123456789abcdef' for c in v) for v in secrets) and len(set(secrets))==8,'Credential format and uniqueness')
    require(all(example[k].startswith('CHANGE_ME_') for k in env if k.endswith('_PASSWORD')),'Public placeholders')
    require((ROOT/'.env').stat().st_mode & 0o777 == 0o600,'Private file mode')
    require(subprocess.run(['git','check-ignore','-q','.env'],cwd=ROOT).returncode==0 and b'.env' not in git('ls-files','-z').split(b'\0'),'Private file excluded')
    paths=set(git('ls-files','--cached','--others','--exclude-standard','-z').split(b'\0'))-{b''}
    for raw in paths:
        path=ROOT/raw.decode()
        if path.is_symlink(): raise ValueError('Symlink requires review')
        if path.is_file(): require_secret_free(path.read_bytes(),secrets)
    for oid in git('rev-list','--objects','--all').splitlines():
        obj=oid.split(b' ',1)[0].decode()
        if git('cat-file','-t',obj).strip()==b'blob': require_secret_free(git('cat-file','blob',obj),secrets)
    for raw in git('ls-files','-z').split(b'\0'):
        if raw: require_secret_free(git('show',':'+raw.decode()),secrets)
    print(f'Current passwords absent from {len(paths)} candidate paths, index and reachable Git blobs: PASS')
    for target,port,cluster in [('oltp',5433,'7712214592623702053'),('analytics',5434,'7712215821642682406')]:
        prefix=target.upper()+'_DB_'; admin=target+'_admin'; db='retail_'+target
        require((env[prefix+'HOST'],env[prefix+'PORT'],env[prefix+'NAME'],env[prefix+'USER'])==('127.0.0.1',str(port),db,admin),target+' config')
        with psycopg.connect(host='127.0.0.1',port=port,dbname=db,user=admin,password=env[prefix+'PASSWORD'],connect_timeout=5) as conn:
            conn.execute('SET TRANSACTION READ ONLY')
            q=conn.execute
            require(q('SELECT current_database(),current_user,session_user').fetchone()==(db,admin,admin),target+' identity')
            require(str(q('SELECT system_identifier FROM pg_control_system()').fetchone()[0])==cluster,target+' cluster')
            require(q('SHOW TimeZone').fetchone()==('UTC',),target+' UTC')
            require(q('SHOW wal_level').fetchone()==(('logical' if target=='oltp' else 'replica'),),target+' WAL')
            require(q("SELECT count(*) FROM pg_hba_file_rules WHERE error IS NOT NULL OR auth_method='trust'").fetchone()==(0,),target+' HBA')
            require(q("SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='migration_meta' AND c.relkind IN ('r','p') AND c.relname<>'schema_migrations'").fetchone()==(0,),target+' no residual probe tables')
            require(q('SELECT count(*) FROM migration_meta.schema_migrations').fetchone()==(0,),target+' empty history')
            require(q("SELECT count(*) FROM pg_roles WHERE rolname !~ '^pg_' AND rolname<>%s AND (has_schema_privilege(rolname,'migration_meta','USAGE') OR has_schema_privilege(rolname,'migration_meta','CREATE') OR has_table_privilege(rolname,'migration_meta.schema_migrations','SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER'))",(admin,)).fetchone()==(0,),target+' effective history privileges')
    print('Phase 2 scoped audit: PASS')
def require_secret_free(data,secrets):
    if any(v.encode() in data for v in secrets): raise ValueError('Current private password found; inspect locally without sharing values')
if __name__=='__main__':
    try: main()
    except Exception as exc:
        print('Audit stopped: '+(str(exc) if isinstance(exc,ValueError) else type(exc).__name__),file=sys.stderr); sys.exit(1)
