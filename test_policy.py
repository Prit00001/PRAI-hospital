import os,tempfile,time,io,zipfile
temp=tempfile.TemporaryDirectory()
os.environ['DATA']=temp.name
os.environ.pop('DATABASE_URL',None)
os.environ['WORKER']='local'
from fastapi.testclient import TestClient
from server import app,PACKS,read,extract,classify,pdf
assert extract('Case no: zz-41\nDOA: 23/09/2020\nClaim amount: INR 1,22,000.00')[0]=={'Case ID':'ZZ-41','Admission':'2020-09-23','Amount':'122000'}
assert extract('DOA: 05/06/2020')[1]==['Admission']
assert extract('Case ID: A\nCase ID: B')[1]==['Case ID']
assert classify('No IOL barcode attached')[0]=='Unknown'
assert classify('IOL sticker')[0]=='Lens barcode'
assert classify('operative notes')[0]=='Procedure note'
with TestClient(app,headers={'x-prai':'1'}) as client:
    def login(r):
        assert client.post('/api/login',json=dict(role=r,hospital='Practice',password=os.getenv('PRAI_PASSWORD','demo7'))).is_success
    def act(action,**kwargs):
        return client.post('/api/action',json={'action':action,**kwargs})
    def first():return client.get('/api/state').json()['cases'][0]
    login('Admin')
    counts={'MC011A':(6,4),'MC020A':(5,3),'SV004A':(7,3),'SV032A':(4,4),'SE020A':(5,3),'SE020B':(5,3)}
    for code in counts:
        for i,stage in enumerate(['Pre-auth','Final']):
            assert act('walk',package=code,stage=stage).is_success
            c=first()
            assert len(c['checklist'])==counts[code][i]
            assert len([x for x in c['checklist'] if x['status']=='Unmatched'])==1
            assert act('sign',id=c['id']).status_code==409
    id=c['id']
    packet=zipfile.ZipFile(io.BytesIO(client.get('/api/packet/'+id).content))
    assert client.post('/api/upload/'+id,files={'file':('scan.png',packet.read('Scan - Lens barcode.png'),'image/png')}).is_success
    for _ in range(180):
        c=first()
        if c['status']!='Processing':break
        time.sleep(.4)
    p=c['docs'][-1]['pages'][0]
    print(p['method'],p['fields'],p['signals'])
    assert p['kind']=='Lens barcode' and not p['verified'] and p['fields']['Case ID']==c['ref']
    assert act('evidence',id=id,page=p['id'],kind=p['kind'],reason='Reviewed').status_code==409
    assert act('field',id=id,page=p['id'],kind=p['kind'],fields=p['fields'],reason='Reviewed').is_success
    login('Billing')
    assert act('evidence',id=id,page=p['id'],kind=p['kind'],reason='Reviewed').status_code==403
    login('Reviewer')
    for x in first()['checklist']:
        assert act('evidence',id=id,page=x['candidates'][0],kind=x['kind'],reason='Verified synthetic heading').is_success
    assert first()['status']=='In review',first()['findings']
    assert act('sign',id=id).is_success
    export=client.get('/api/report?id='+id).content
    assert 'SE020B' in pdf.open(stream=export)[0].get_text()
    assert act('unverify',id=id,kind=p['kind']).is_success
    assert first()['status']=='Needs attention'
    print('12 checklists and end-to-end evidence checks passed')
