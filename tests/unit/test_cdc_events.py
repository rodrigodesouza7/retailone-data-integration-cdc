import sys
from pathlib import Path
import pytest
from decimal import Decimal
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src'))
from retail_data.cdc.events import decode_decimal, validate

@pytest.mark.parametrize('wire,scale,expected',[('AQ==',2,'0.01'),('/w==',2,'-0.01'),('JxA=',2,'100.00')])
def test_decimal(wire,scale,expected):
    assert decode_decimal(wire,scale)==Decimal(expected)

def test_invalid_topic():
    with pytest.raises(ValueError): validate('wrong',b'{}',None)

def test_invalid_key():
    with pytest.raises(ValueError): validate('retailone_v2.retail.customers',b'{}',None)
