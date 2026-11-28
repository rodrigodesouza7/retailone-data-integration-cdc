"""Serialize orchestrated runs and publish timestamped local audit evidence."""
import fcntl
import json
import subprocess
import sys
import time
from uuid import uuid4
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT/'.retailone-runtime'

def publish(status, **fields):
    tmp = STATE/'audit.tmp'
    tmp.write_text(json.dumps({'status':status,'observed_at':datetime.now(timezone.utc).isoformat(), **fields}, indent=2))
    tmp.replace(STATE/'audit.json')
    if status in ('PASS','FAIL'):
        with (STATE/'runs.jsonl').open('a') as f:
            f.write((STATE/'audit.json').read_text().replace('\n','')+'\n')

def main():
    STATE.mkdir(mode=0o700, exist_ok=True)
    with (STATE/'pipeline.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        stage = 'starting'
        run_id=str(uuid4()); started=time.monotonic(); durations={}
        try:
            publish('RUNNING', stage=stage)
            for stage in ('ingest_bronze','build_silver','build_gold','audit_final','observe_pipeline'):
                publish('RUNNING', stage=stage)
                tick=time.monotonic()
                result = subprocess.run([sys.executable,str(ROOT/'scripts'/f'{stage}.py')],cwd=ROOT,check=True,text=True,stdout=subprocess.PIPE if stage in ('audit_final','observe_pipeline') else None)
                durations[stage]=time.monotonic()-tick
                if stage=='audit_final':
                    evidence=next(json.loads(line) for line in result.stdout.splitlines() if line.startswith('{'))
                if stage=='observe_pipeline':
                    metrics=json.loads(result.stdout.splitlines()[-1])
                if result.stdout: print(result.stdout)
            publish('PASS', evidence=evidence, metrics=metrics, run_id=run_id, durations=durations, elapsed=time.monotonic()-started)
        except BaseException:
            publish('FAIL', stage=stage, run_id=run_id, durations=durations, elapsed=time.monotonic()-started)
            raise
if __name__ == '__main__':
    main()
