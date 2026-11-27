"""Apply connector configuration without sending a literal password."""
import json
from http.client import RemoteDisconnected
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]
NAME = 'retailone-postgres-v2'
URL = 'http://127.0.0.1:8083'

def request(method, path, data=None):
    req = Request(URL + path, data=None if data is None else json.dumps(data).encode(),
                  headers={'Content-Type': 'application/json'}, method=method)
    with urlopen(req, timeout=30) as response:
        return json.loads(response.read() or b'null')

def wait_running(timeout=120):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            status = request('GET', f'/connectors/{NAME}/status')
        except HTTPError as exc:
            if exc.code not in (404, 409, 503):
                raise
        except (URLError, RemoteDisconnected, TimeoutError):
            pass
        else:
            states = [status['connector']['state']] + [t['state'] for t in status['tasks']]
            if 'FAILED' in states:
                raise RuntimeError('Connector/task failed; inspect sanitized logs locally')
            if len(states) == 2 and all(s == 'RUNNING' for s in states):
                return
        time.sleep(2)
    raise RuntimeError('Connector readiness timeout')

def wait_api(timeout=120):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            request('GET', '/')
            request('GET', '/connectors')
            print('Kafka Connect API ready')
            return
        except (URLError, RemoteDisconnected, TimeoutError, OSError):
            time.sleep(3)
    raise RuntimeError('Kafka Connect API readiness timeout')


def main():
    wait_api()
    config = json.loads((ROOT/'infrastructure/debezium/retailone-postgres-v2.json').read_text())['config']
    if config['database.password'] != '${env:OLTP_CDC_PASSWORD}':
        raise RuntimeError('Expected credential reference')
    config['name'] = NAME
    validation = request('PUT', '/connector-plugins/'+config['connector.class']+'/config/validate', config)
    if validation['error_count']:
        names = [c['value']['name'] for c in validation['configs'] if c['value']['errors']]
        raise RuntimeError('Validation failed: '+', '.join(names))
    request('PUT', f'/connectors/{NAME}/config', config)
    wait_running()
    stored = request('GET', f'/connectors/{NAME}/config')
    if stored.get('database.password') != config['database.password']:
        raise RuntimeError('Credential reference not confirmed by REST')
    print('Connector RUNNING; credential reference confirmed')

if __name__ == '__main__':
    main()
