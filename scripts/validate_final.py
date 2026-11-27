"""One local regression and demonstration; no infrastructure reset."""
import os
import subprocess
import sys
import time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def run(*args, env=None):
    start=time.monotonic()
    print('START', ' '.join(args), flush=True)
    subprocess.run([sys.executable,*args],cwd=ROOT,env=env,check=True)
    print(f'PASS {args[0]} elapsed={time.monotonic()-start:.2f}s',flush=True)

def main():
    env=os.environ.copy()
    for name in ('CONNECTIVITY','MIGRATION','CDC','BRONZE','SILVER'):
        env[f'RETAIL_{name}_INTEGRATION']='1'
    run('-m','pip','check')
    run('-m','compileall','-q','src','scripts','tests')
    run('-m','pytest','-v','-s',env=env)
    for script in ('ingest_bronze','build_silver','build_gold','audit_final'):
        run(f'scripts/{script}.py')
    print('FINAL LOCAL VALIDATION: PASS')
if __name__=='__main__': main()
