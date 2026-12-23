import tempfile,os,time
tmp=tempfile.TemporaryDirectory()
os.environ['DATA']=tmp.name
os.environ.pop('DATABASE_URL',None)
os.environ['WORKER']='local'
from fastapi.testclient import TestClient
from server import app,sample,metrics,pdf,read
assert metrics([dict(locked=list(range(10)),truth=list(range(2,14)))])['precision']==80
assert metrics([dict(locked=list(range(10)),truth=list(range(2,14)))])['recall']==66.7
assert metrics([])['precision'] is None
assert read(sample('Lab report','RB-1042','DEMO-A',scan=True))[0][1]['fields']['Case ID']=='RB-1042'
with TestClient(app,headers={'x-prai':'1'}) as client:
    def login(r='Admin',h='Practice'):
        assert client.post('/api/login',json=dict(role=r,hospital=h,password=os.getenv('PRAI_PASSWORD','demo7'))).is_success
    def state():return client.get('/api/state').json()
    login()
    s=state();assert len(s['cases'])==30
    c=s['cases'][0];id=c['id']
    def act(action,id=id,**kw):return client.post('/api/action',json=dict(action=action,id=id,**kw))
    def wait():
        for _ in range(80):
            x=state()['cases'][0]
            if x['status']!='Processing':return x
            time.sleep(.2)
        raise AssertionError('queue stalled')
    def put(raw,replace=''):
        return client.post('/api/upload/'+id,data={'replace':replace},files={'file':('same.pdf',raw,'application/pdf')})
    assert 'reference' not in s['cases'][11]
    assert act('score',id=s['cases'][11]['id'],reveal=True).status_code==403
    assert act('run',id=s['cases'][11]['id']).status_code==409
    assert act('freeze').is_success
    for x in s['cases'][10:]:
        assert act('run',id=x['id']).is_success
        assert act('lock',id=x['id']).is_success
        assert act('score',id=x['id'],reveal=True).is_success
    assert state()['metrics']['Held-out']['locked']==20
    data=client.get('/api/report?group=Held-out').content
    assert 'Held-out' in pdf.open(stream=data)[0].get_text()
    open('sample-report.pdf','wb').write(data)
    open('samples.zip','wb').write(client.get('/api/samples').content)
    assert act('sign').status_code==409
    lab=sample('Lab report','RB-1042','DEMO-A')
    assert put(lab,c['docs'][1]['id']).is_success
    assert len(wait()['findings'])==2
    assert put(lab).status_code==409
    assert put(sample('Procedure note','RB-1042','DEMO-A')).is_success
    assert len(wait()['findings'])==1
    assert act('verify').is_success
    login('Billing');assert act('sign').status_code==403
    login();assert act('sign').is_success
    assert put(b'%PDF-invalid').is_success
    assert wait()['status']=='Processing failed'
    assert act('sign').status_code==409 and act('verify').status_code==409
    assert act('help',category='Technical issue').is_success
    login('Support');assert 'cases' not in state() and 'RB-' not in str(state())
    login('Admin','Evaluation')
    assert client.get('/api/page/'+id+'/'+c['docs'][0]['pages'][0]['id']).status_code==404
    assert act('start').is_success
    assert act('setup',team='test',goal='test',reviewer='test',limit=1).is_success
    row=dict(ref='RB-9000',package='Other',amount=1)
    response=act('create',rows=[row]);ident=response.json()[0]
    assert act('run',id=ident).is_success and state()['cases'][0]['findings'][0]['id']=='scope'
    assert act('create',rows=[row]).status_code==409
    assert act('clock',offset=7).is_success and act('run',id=ident).status_code==409
    assert act('delete',id=ident).is_success and not state()['cases']
    print('API and engine checks passed')
