"""Connections with explicit transaction boundaries; no implicit retries."""
from contextlib import contextmanager
from .config import load_settings

@contextmanager
def connect(target, role, *, env_file=None):
    import psycopg
    cfg = load_settings(target,role,env_file)
    with psycopg.connect(host=cfg.host,port=cfg.port,dbname=cfg.dbname,user=cfg.user,password=cfg.password,connect_timeout=5,application_name='retailone-python') as conn:
        identity = conn.execute('SELECT current_database(), current_user, session_user').fetchone()
        if identity != (cfg.dbname,cfg.user,cfg.user):
            raise ValueError('Unexpected database identity')
        yield conn
