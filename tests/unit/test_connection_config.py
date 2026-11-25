import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src'))
from retail_data.common.config import settings, ROLES

@pytest.mark.parametrize('target,role',[(t,r) for t,rs in ROLES.items() for r in rs])
def test_settings(target,role):
    p=target.upper(); c=p+('_DB' if role=='admin' else '_'+role.upper())
    values={p+'_DB_HOST':'127.0.0.1',p+'_DB_PORT':'5433' if target=='oltp' else '5434',p+'_DB_NAME':'retail_'+target,c+'_USER':target+'_'+role,c+'_PASSWORD':'synthetic-test-secret'}
    cfg=settings(values,target,role)
    assert cfg.user==target+'_'+role
    assert 'synthetic-test-secret' not in repr(cfg)
    for key in values:
        with pytest.raises(ValueError): settings(dict(values,**{key:''}),target,role)
