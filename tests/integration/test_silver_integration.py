import os,sys,subprocess
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[2]
pytestmark=pytest.mark.skipif(os.getenv('RETAIL_SILVER_INTEGRATION')!='1',reason='Explicit opt-in')

def test_build_and_replay():
    for args in ([],['--replay'],[]):
        subprocess.run([sys.executable,str(ROOT/'scripts/build_silver.py'),*args],cwd=ROOT,check=True)
