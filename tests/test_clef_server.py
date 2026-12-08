from types import SimpleNamespace
import pytest
from dme.clef_server import checked_length, Request

def tokenizer(text,add_special_tokens=False):
    return SimpleNamespace(input_ids=list(text))

def encoder(tokenizer,record,max_length,processor):
    # Synthetic upstream: 10 fixed tokens; state would be silently clipped.
    return SimpleNamespace(input_ids=list(range(min(10+len(record['state']),max_length))))

def test_fits_exactly():
    assert checked_length(encoder,tokenizer,None,{'state':'abc'},13)==13

def test_rejects_truncation():
    with pytest.raises(ValueError):
        checked_length(encoder,tokenizer,None,{'state':'abcd'},13)

def test_rejects_multimedia():
    with pytest.raises(ValueError):
        Request.model_validate({'model':'clef-flash','state':'abc','questions':{'q':{'type':'noul','instructions':'test'}},'images':['example']})
