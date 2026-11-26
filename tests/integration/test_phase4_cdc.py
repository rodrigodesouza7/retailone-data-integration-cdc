import os
import sys
from pathlib import Path
import subprocess
import pytest

@pytest.mark.skipif(os.getenv('RETAIL_CDC_INTEGRATION')!='1',reason='Requires running local CDC stack and pauses Connect')
def test_phase4():
    root=Path(__file__).resolve().parents[2]
    subprocess.run([sys.executable,str(root/'scripts/validate_phase4.py')],cwd=root,check=True,timeout=900)
