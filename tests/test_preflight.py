import pytest
from dme.preflight import check_kev,check_clef
REV='a'*40
def kev():
    return {'models':[{'name':'kev-latest','run':'jaredpalmer/kev-9b@'+REV,'device':'cuda','backend':'torch','dtype':'bf16','truncate_states':False}]}
def test_kev_identity():
    assert check_kev(kev(),REV,'kev-latest')['provider']=='kev'
@pytest.mark.parametrize('key,val',[('run','runs/smoke'),('device','cpu'),('dtype','fp32'),('truncate_states',True),('truncate_states',None)])
def test_kev_fail_closed(key,val):
    p=kev();p['models'][0][key]=val
    with pytest.raises(ValueError): check_kev(p,REV,'kev-latest')
def test_clef_revision():
    p={'status':'ready','model':'clef-flash','precision':'bf16','revision':REV}
    assert check_clef(p,REV,'clef-flash')['revision']==REV
    with pytest.raises(ValueError): check_clef(p,'b'*40,'clef-flash')

    with pytest.raises(ValueError): check_clef(p,REV,'wrong-model')
