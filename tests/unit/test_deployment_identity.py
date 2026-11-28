import sys
from pathlib import Path
from uuid import UUID
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from retail_data.common.identity import source_epoch


def test_preserve_recovered_source():
    assert source_epoch('7712956258266644518') == UUID('8c863ead-109f-5e60-a178-b1c131dcfa17')


def test_distinct_sources():
    assert source_epoch('123') != source_epoch('456')


@pytest.mark.parametrize('value', [None, '', 'abc', '0', '-1'])
def test_invalid_source(value):
    with pytest.raises(ValueError):
        source_epoch(value)
