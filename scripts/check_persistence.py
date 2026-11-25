"""Opt-in committed probe, restart and cleanup on known local clusters."""
import argparse
from pathlib import Path
import secrets
import subprocess
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from retail_data.common.database import connect

EXPECTED={'oltp':'7712214592623702053','analytics':'7712215821642682406'}

def verify(conn,target):
    if str(conn.execute('SELECT system_identifier FROM pg_control_system()').fetchone()[0])!=EXPECTED[target]:
        raise ValueError('Unexpected cluster')

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--restart',action='store_true',required=True); parser.parse_args()
    from psycopg import sql, errors, OperationalError
    for target in EXPECTED:
        name='persistence_probe_'+secrets.token_hex(8)
        table=sql.Identifier('migration_meta',name)
        created=False
        try:
            with connect(target,'admin') as conn:
                verify(conn,target)
                conn.execute(sql.SQL('CREATE TABLE {} (id integer PRIMARY KEY, value integer NOT NULL CHECK(value>0))').format(table))
                conn.execute(sql.SQL('INSERT INTO {} VALUES (1,10)').format(table))
            created=True
            try:
                with connect(target,'admin') as conn:
                    verify(conn,target)
                    conn.execute(sql.SQL('INSERT INTO {} VALUES (2,20)').format(table))
                    conn.execute(sql.SQL('INSERT INTO {} VALUES (3,0)').format(table))
            except errors.CheckViolation: pass
            else: raise ValueError('Constraint not enforced')
            with connect(target,'admin') as conn:
                verify(conn,target)
                if conn.execute(sql.SQL('SELECT * FROM {} ORDER BY id').format(table)).fetchall()!=[(1,10)]: raise ValueError('Rollback failed')
            other='analytics' if target=='oltp' else 'oltp'
            with connect(other,'admin') as conn:
                verify(conn,other)
                if conn.execute('SELECT to_regclass(%s)',('migration_meta.'+name,)).fetchone()[0] is not None: raise ValueError('Isolation failed')
            subprocess.run(['docker','compose','restart','postgres-'+target],cwd=Path(__file__).resolve().parents[1],check=True)
            for _ in range(60):
                try:
                    with connect(target,'admin') as conn:
                        verify(conn,target)
                        if conn.execute(sql.SQL('SELECT * FROM {}').format(table)).fetchall()!=[(1,10)]: raise ValueError('Persistence failed')
                    break
                except OperationalError: time.sleep(1)
            else: raise ValueError('Database not ready')
            print(target+': constraint, rollback, isolation, restart persistence PASS')
        finally:
            if created:
                with connect(target,'admin') as conn:
                    verify(conn,target)
                    conn.execute(sql.SQL('DROP TABLE {}').format(table))
                print(target+': probe cleanup PASS')

if __name__=='__main__':
    try: main()
    except Exception as exc:
        print('Validation stopped: '+type(exc).__name__,file=sys.stderr); sys.exit(1)
