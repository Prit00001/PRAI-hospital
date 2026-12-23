import tempfile,os
tmp=tempfile.TemporaryDirectory()
os.environ['DATA']=tmp.name
os.environ.pop('DATABASE_URL',None)
from fastapi.testclient import TestClient
from server import app,regions
with TestClient(app,headers={'x-prai':'1'}) as t:
    assert t.post('/api/login',json=dict(role='Admin',hospital='Practice',password='demo7')).is_success
    def post(action,**kw):return t.post('/api/action',json=dict(action=action,**kw))
    for j,rules in regions.sets.items():
        assert post('empty').is_success and post('start').is_success
        for code,rule in rules.items():
            for stage in ('Final','Pre-auth'):
                assert post('walk',package=code,stage=stage,region=j).is_success
                c=t.get('/api/state').json()['cases'][0]
                assert c['region']==j and c['package']==code
                assert [k['kind'] for k in c['checklist'] if k['status']=='Unmatched']==rule[stage][-1:],(j,code,stage,c['checklist'])
        print(j,len(rules)*2,'passed',flush=True)
    for j in ('AAA','AA-MMJAY','IN','UP','BR','KL'):
        assert not post('walk',package='MO018F',stage='Final',region=j).is_success
