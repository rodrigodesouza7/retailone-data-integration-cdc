import os,sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src'))
from retail_data.common.database import connect
pytestmark=pytest.mark.skipif(os.getenv('RETAIL_BRONZE_INTEGRATION')!='1',reason='Explicit opt-in')
def test_bronze_permissions_and_checkpoint():
    with connect('analytics','ingest') as db:
        assert db.execute("SELECT has_table_privilege(current_user,'bronze.events','INSERT'),has_table_privilege(current_user,'bronze.events','UPDATE'),has_table_privilege(current_user,'bronze.events','DELETE')").fetchone()==(True,False,False)
        assert db.execute('SELECT count(*) FROM bronze.events').fetchone()[0]>=184
        assert db.execute("SELECT count(*) FROM bronze.events WHERE parse_status='invalid'").fetchone()[0]==0
        assert db.execute('SELECT count(*) FROM bronze.events e LEFT JOIN bronze.checkpoints c USING(stream_epoch,topic,partition_id) WHERE c.next_offset IS NULL OR e.kafka_offset>=c.next_offset').fetchone()[0]==0
