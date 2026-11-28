"""Run dbt with existing least-privilege credentials, then reconcile."""
import os,sys,subprocess,tempfile,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from retail_data.common.config import load_settings
from retail_data.common.database import connect

def main():
    cfg=load_settings('analytics','transform')
    env=os.environ.copy()
    env.update(RETAIL_DBT_HOST=cfg.host,RETAIL_DBT_PORT=str(cfg.port),RETAIL_DBT_DB=cfg.dbname,RETAIL_DBT_USER=cfg.user,DBT_ENV_SECRET_RETAIL_PASSWORD=cfg.password)
    dbt=Path(sys.executable).parent/'dbt'
    if not dbt.is_file(): raise RuntimeError('dbt not installed in active environment')
    subprocess.run([sys.executable,str(ROOT/'scripts/build_silver.py'),'--replay'],check=True)
    subprocess.run([sys.executable,str(ROOT/'scripts/build_history.py')],check=True)
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copyfile(ROOT/'dbt/config/profiles.yml.example',Path(tmp)/'profiles.yml')
        subprocess.run([str(dbt),'build','--project-dir',str(ROOT/'dbt'),'--profiles-dir',tmp],env=env,check=True)
    from reconcile_gold import reconcile
    reconcile()
if __name__=='__main__': main()
