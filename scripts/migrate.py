"""RetailOne transactional SQL migrations; status by default."""
import argparse
from dataclasses import dataclass
import hashlib
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {'oltp': ('retail_oltp','oltp_admin',5433),
           'analytics': ('retail_analytics','analytics_admin',5434)}
LOCK = (723891, 2)
NAME = re.compile(r'([0-9]{3})_[a-z][a-z0-9_]*\.sql')
DDL = '''CREATE SCHEMA migration_meta;
REVOKE ALL ON SCHEMA migration_meta FROM PUBLIC;
CREATE TABLE migration_meta.schema_migrations (
 version integer PRIMARY KEY CHECK (version > 0),
 filename text NOT NULL UNIQUE,
 checksum text NOT NULL CHECK (checksum ~ '^[0-9a-f]{64}$'),
 applied_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
 applied_by text NOT NULL DEFAULT SESSION_USER,
 execution_ms bigint NOT NULL CHECK (execution_ms >= 0)
);
REVOKE ALL ON TABLE migration_meta.schema_migrations FROM PUBLIC;'''

class MigrationError(ValueError):
    pass

@dataclass(frozen=True)
class Migration:
    version: int
    filename: str
    checksum: str
    statements: tuple


def split_sql(source):
    """Restricted SQL lexer: comments, standard strings and dollar bodies.
    Reject escape strings/backslashes outside dollar bodies; trusted SQL only.
    """
    parts, buf = [], []
    i = 0
    while i < len(source):
        if source.startswith('--', i):
            end = source.find('\n', i)
            i = len(source) if end < 0 else end
            buf.append(' ')
        elif source.startswith('/*', i):
            depth = 1
            i += 2
            while i < len(source) and depth:
                if source.startswith('/*', i): depth += 1; i += 2
                elif source.startswith('*/', i): depth -= 1; i += 2
                else: i += 1
            if depth: raise MigrationError('Unclosed comment')
            buf.append(' ')
        elif source[i] in "\"'":
            q = source[i]; start = i; i += 1
            while i < len(source):
                if source[i] == '\\': raise MigrationError('Backslash in quoted SQL unsupported')
                if source[i] == q:
                    i += 1
                    if i < len(source) and source[i] == q: i += 1; continue
                    break
                i += 1
            else: raise MigrationError('Unclosed quote')
            buf.append(source[start:i])
        elif source[i] == '$' and (m := re.match(r'\$(?:[A-Za-z_][A-Za-z_0-9]*)?\$', source[i:])):
            tag = m.group(); end = source.find(tag, i+len(tag))
            if end < 0: raise MigrationError('Unclosed dollar quote')
            end += len(tag); buf.append(source[i:end]); i = end
        elif source[i] == ';':
            if ''.join(buf).strip(): parts.append(''.join(buf).strip())
            buf = []; i += 1
        elif source[i] == '\\': raise MigrationError('Shell/psql commands unsupported')
        else: buf.append(source[i]); i += 1
    if ''.join(buf).strip(): parts.append(''.join(buf).strip())
    for stmt in parts:
        # Restrict top-level commands; not a sandbox for malicious SQL.
        if not re.match(r'(?is)^(CREATE|ALTER|DROP|GRANT|REVOKE|INSERT|UPDATE|DELETE|COMMENT)\b', stmt):
            raise MigrationError('Unsupported top-level SQL command')
        if re.match(r'(?is)^CREATE\s+(?:UNIQUE\s+)?INDEX\s+CONCURRENTLY\b', stmt):
            raise MigrationError('Nontransactional index unsupported')
    if not parts: raise MigrationError('Empty migration')
    return tuple(parts)


def discover(directory):
    result = []
    for path in sorted(directory.iterdir()):
        if path.name == '.gitkeep': continue
        match = NAME.fullmatch(path.name)
        if not match or path.is_symlink() or not path.is_file(): raise MigrationError('Unexpected migration entry')
        raw = path.read_bytes()
        result.append(Migration(int(match[1]), path.name, hashlib.sha256(raw).hexdigest(), split_sql(raw.decode('utf-8'))))
    if [m.version for m in result] != list(range(1,len(result)+1)):
        raise MigrationError('Versions must be contiguous starting at 001')
    return result


def pending(migrations, history):
    expected = [(m.version,m.filename,m.checksum) for m in migrations]
    if list(history) != expected[:len(history)]: raise MigrationError('History mismatch: missing, changed or out-of-order migration')
    return migrations[len(history):]


def effective_role(target, migration):
    if target == 'oltp':
        return 'oltp_admin' if migration.filename == '004_cdc_publication.sql' else 'oltp_owner'
    return 'analytics_owner'


def connect(target):
    import psycopg
    from dotenv import dotenv_values
    db, admin, port = TARGETS[target]
    cfg = dotenv_values(ROOT / '.env', interpolate=False)
    prefix = target.upper()+'_DB_'
    for key, value in {'HOST':'127.0.0.1','PORT':str(port),'NAME':db,'USER':admin}.items():
        if cfg.get(prefix+key) != value: raise MigrationError('Unexpected target configuration')
    password = cfg.get(prefix+'PASSWORD') or ''
    if not re.fullmatch('[0-9a-f]{64}',password): raise MigrationError('Invalid credential format')
    return psycopg.connect(host='127.0.0.1',port=port,dbname=db,user=admin,password=password,connect_timeout=5,autocommit=True)


def identity(conn, target, expected_cluster=None):
    db, admin, _ = TARGETS[target]
    row = conn.execute('SELECT current_database(), session_user, current_user, system_identifier::text FROM pg_control_system()').fetchone()
    if row[:3] != (db,admin,admin) or (expected_cluster and row[3] != expected_cluster):
        raise MigrationError('Unexpected database identity')
    return row[3]


def acquire(conn, timeout=10):
    deadline = time.monotonic()+timeout
    while not conn.execute('SELECT pg_try_advisory_lock(%s,%s)',LOCK).fetchone()[0]:
        if time.monotonic() >= deadline: raise MigrationError('Migration lock timeout')
        time.sleep(.1)


def history(conn, admin):
    schema, table = conn.execute("SELECT to_regnamespace('migration_meta'), to_regclass('migration_meta.schema_migrations')").fetchone()
    if schema is None and table is None: return None
    if schema is None or table is None: raise MigrationError('Incomplete history bootstrap')
    owners = conn.execute("SELECT pg_get_userbyid(n.nspowner),pg_get_userbyid(c.relowner),c.relkind FROM pg_namespace n JOIN pg_class c ON c.relnamespace=n.oid WHERE n.nspname='migration_meta' AND c.relname='schema_migrations'").fetchone()
    if owners != (admin,admin,'r'): raise MigrationError('Unexpected history ownership')
    columns = conn.execute("SELECT column_name,data_type,is_nullable FROM information_schema.columns WHERE table_schema='migration_meta' AND table_name='schema_migrations' ORDER BY ordinal_position").fetchall()
    if columns != [(n,t,'NO') for n,t in [('version','integer'),('filename','text'),('checksum','text'),('applied_at','timestamp with time zone'),('applied_by','text'),('execution_ms','bigint')]]: raise MigrationError('Unexpected history columns')
    acl = conn.execute("""SELECT count(*) FROM (SELECT nspowner AS owner,coalesce(nspacl,acldefault('n',nspowner)) AS acl FROM pg_namespace WHERE nspname='migration_meta' UNION ALL SELECT relowner,coalesce(relacl,acldefault('r',relowner)) FROM pg_class WHERE oid='migration_meta.schema_migrations'::regclass) a CROSS JOIN LATERAL aclexplode(a.acl) x WHERE x.grantee<>a.owner""").fetchone()[0]
    if acl: raise MigrationError('Unexpected history grants')
    return conn.execute('SELECT version,filename,checksum FROM migration_meta.schema_migrations ORDER BY version').fetchall()


def run(conn,target,migrations,apply=False,expected_cluster=None,timeout=10):
    from psycopg import sql
    cluster = identity(conn,target,expected_cluster)
    admin = TARGETS[target][1]
    acquire(conn,timeout)
    try:
        with conn.transaction():
            if not apply: conn.execute('SET TRANSACTION READ ONLY')
            rows = history(conn,admin)
            todo = pending(migrations,rows or [])
            if rows is None and apply:
                for stmt in split_sql(DDL): conn.execute(stmt,prepare=True)
                if history(conn,admin) != []: raise MigrationError('Bootstrap validation failed')
        print(f'{target}: cluster={cluster}; applied={len(rows or [])}; pending={len(todo)}; history={"initialized" if rows is not None or apply else "absent"}')
        if not apply: return
        for m in todo:
            with conn.transaction():
                conn.execute("SET LOCAL search_path = pg_catalog")
                conn.execute("SET LOCAL standard_conforming_strings = on")
                conn.execute("SET LOCAL lock_timeout = '10s'")
                conn.execute(sql.SQL('SET LOCAL ROLE {}').format(sql.Identifier(effective_role(target,m))))
                start = time.monotonic_ns()
                for stmt in m.statements: conn.execute(stmt,prepare=True)
                elapsed = (time.monotonic_ns()-start)//1_000_000
                conn.execute('RESET ROLE')
                conn.execute('INSERT INTO migration_meta.schema_migrations(version,filename,checksum,execution_ms) VALUES (%s,%s,%s,%s)',(m.version,m.filename,m.checksum,elapsed))
            print(f'{target}: committed {m.filename}')
    finally:
        conn.execute('SELECT pg_advisory_unlock(%s,%s)',LOCK)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target',required=True,choices=TARGETS)
    parser.add_argument('--apply',action='store_true')
    parser.add_argument('--expected-cluster',help='Optional expected PostgreSQL system identifier; required for apply')
    args = parser.parse_args()
    if args.apply and not args.expected_cluster: parser.error('--apply requires --expected-cluster')
    try:
        migrations = discover(ROOT/'sql'/'migrations'/args.target)
        with connect(args.target) as conn: run(conn,args.target,migrations,args.apply,args.expected_cluster)
    except MigrationError as exc:
        print(f'Migration stopped: {exc}',file=sys.stderr); return 1
    except Exception as exc:
        print(f'Migration stopped: {type(exc).__name__}; SQLSTATE={getattr(exc,"sqlstate",None)}',file=sys.stderr); return 1
    return 0

if __name__ == '__main__': raise SystemExit(main())
