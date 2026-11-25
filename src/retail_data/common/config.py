"""Explicit local RetailOne connection configuration."""
from dataclasses import dataclass, field
from pathlib import Path

ROLES = {'oltp': ('admin','app','cdc','readonly'), 'analytics': ('admin','ingest','transform','readonly')}

@dataclass(frozen=True)
class Settings:
    host: str
    port: int
    dbname: str
    user: str
    password: str = field(repr=False)


def settings(values, target, role):
    if target not in ROLES or role not in ROLES[target]:
        raise ValueError('Invalid target or role')
    prefix = target.upper()
    credential = prefix + ('_DB' if role == 'admin' else '_' + role.upper())
    expected = ('127.0.0.1', '5433' if target == 'oltp' else '5434', 'retail_'+target, target+'_'+role)
    actual = tuple(values.get(k) for k in (prefix+'_DB_HOST',prefix+'_DB_PORT',prefix+'_DB_NAME',credential+'_USER'))
    password = values.get(credential+'_PASSWORD')
    if actual != expected or not password or password.startswith('CHANGE_ME'):
        raise ValueError('Invalid local database configuration')
    return Settings(actual[0],int(actual[1]),actual[2],actual[3],password)


def load_settings(target, role, env_file=None):
    from dotenv import dotenv_values
    path = Path(env_file) if env_file else Path(__file__).resolve().parents[3]/'.env'
    return settings(dotenv_values(path, interpolate=False),target,role)
