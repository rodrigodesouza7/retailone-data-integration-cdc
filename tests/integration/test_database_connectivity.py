"""Opt-in read-only checks against existing local project databases."""
import os
import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src'))
from retail_data.common.config import ROLES
from retail_data.common.database import connect
pytestmark=pytest.mark.skipif(os.getenv('RETAIL_CONNECTIVITY_INTEGRATION')!='1',reason='Explicit opt-in required')

@pytest.mark.parametrize('target,role',[(t,r) for t,rs in ROLES.items() for r in rs])
def test_connection(target,role):
    with connect(target,role) as conn:
        assert conn.execute('SELECT 1').fetchone()==(1,)
        assert conn.execute('SHOW TimeZone').fetchone()==('UTC',)
        if role!='admin':
            assert conn.execute("SELECT has_schema_privilege(current_user,'migration_meta','USAGE')").fetchone()==(False,)
