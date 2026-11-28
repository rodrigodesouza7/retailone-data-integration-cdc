"""Serialize orchestrated runs and publish timestamped local audit evidence."""
import fcntl
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT/'.retailone-runtime'

def publish(status, **fields):
    tmp = STATE/'audit.tmp'
    tmp.write_text(json.dumps({'status':status,'observed_at':datetime.now(timezone.utc).isoformat(), **fields}, indent=2))
    tmp.replace(STATE/'audit.json')

def main():
    STATE.mkdir(mode=0o700, exist_ok=True)
    with (STATE/'pipeline.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        stage = 'starting'
        try:
            publish('RUNNING', stage=stage)
            for stage in ('ingest_bronze','build_silver','build_gold','audit_final'):
                publish('RUNNING', stage=stage)
                result = subprocess.run([sys.executable,str(ROOT/'scripts'/f'{stage}.py')],cwd=ROOT,check=True,text=True,stdout=subprocess.PIPE if stage=='audit_final' else None)
            evidence = next(json.loads(line) for line in result.stdout.splitlines() if line.startswith('{'))
            print(result.stdout)
            publish('PASS', evidence=evidence)
        except BaseException:
            publish('FAIL', stage=stage)
            raise
if __name__ == '__main__':
    main()
