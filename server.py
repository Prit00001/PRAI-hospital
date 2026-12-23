import regions
import policy
import os,time,secrets,copy,threading,shutil,csv,zipfile,textwrap
from contextlib import contextmanager,asynccontextmanager
from fastapi import FastAPI,Request,HTTPException,UploadFile,Form
from fastapi.responses import Response,FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import create_engine,text
from engine import *
root=Path(os.getenv('DATA','data'));root.mkdir(exist_ok=True)
db=create_engine(os.getenv('DATABASE_URL','sqlite:///'+str(root/'pilot.sqlite')))
def uid():return secrets.token_hex(12)
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def today():return dt.datetime.now(dt.timezone(dt.timedelta(hours=5.5))).date()
def require(test,msg='Permission denied',code=403):
    if not test:raise HTTPException(code,msg)
def audit(s,user,event,case=''):
    s['audit'].insert(0,dict(at=now(),actor=user,event=event,case=case))
def empty():
    return dict(start='',clock=0,limit=50,team='Billing desk',goal='Measure verified issues and review time',reviewer='Hospital reviewer',cases=[],audit=[],tickets=[],jobs=[],days={},rule=copy.deepcopy(RULE),frozen=False)
def day(s):return (today()-dt.date.fromisoformat(s['start'])).days+1+s['clock'] if s['start'] else 0
@contextmanager
def store(h):
    with db.begin() as con:
        if db.dialect.name=='sqlite':con.exec_driver_sql('BEGIN IMMEDIATE')
        row=con.execute(text('SELECT payload FROM pilot WHERE hospital=:h'+(' FOR UPDATE' if db.dialect.name=='postgresql' else '')),dict(h=h)).scalar()
        s=json.loads(row)
        before=json.dumps(s)
        yield s
        if before!=json.dumps(s):con.execute(text('UPDATE pilot SET payload=:p WHERE hospital=:h'),dict(p=json.dumps(s),h=h))
def new(ref,package,amount,stage='Final',cohort='Practice',service='2026-11-10',region='KL'):
    require(region in regions.sets,'Unsupported region',400)
    require(re.fullmatch('[A-Z0-9-]{3,24}',ref) and package in ['DEMO-A','DEMO-B','Other',*regions.sets[region]] and stage in ['Final','Pre-auth'] and cohort in ['Practice','Held-out','Shadow'] and str(amount).isdigit() and 0<int(amount)<10**10,'Invalid case metadata',400)
    try:dt.date.fromisoformat(service)
    except ValueError:raise HTTPException(400,'Invalid service date')
    return dict(id=uid(),region=region,ref=ref,service=service,stage=stage,cohort=cohort,paise=int(amount)*100,package=package,status='Draft',docs=[],findings=[],runs=[],events=[],signature=False,updated=now(),owner='Billing',times={},notes='',query='',due='',draft='')
def attach(c,h,raw,replace='',parsed=None):
    digest=hashlib.sha256(raw).hexdigest()
    require(not any(d['hash']==digest and d['active'] for d in c['docs']),'Duplicate document',409)
    pages=parsed if parsed is not None else read(raw)
    path=root/h/c['id'];path.mkdir(parents=True,exist_ok=True)
    d=dict(id=uid(),hash=digest,pages=[],active=True)
    for png,p in pages:
        p['id']=uid();(path/p['id']).write_bytes(png);d['pages'].append(p)
    (path/d['id']).write_bytes(raw)
    for old in c['docs']:
        if old['id']==replace:old['active']=False
    c['docs'].append(d);c['confirmed']={}
def run(c,s):
    c['findings']=check(c,s['rule'])
    c['dismissed']=[]
    c.pop('corrected',None)
    c['status']='Needs attention' if c['findings'] else 'In review'
    c['updated']=now()
    c['runs'].append(dict(at=now(),version=regions.info(c)['version'] if regions.supported(c) else s['rule']['version'],confirmations=copy.deepcopy(c.get('confirmed',{})),issues=c['findings'],pages=[dict(id=p['id'],fields=p['fields'].copy(),kind=p['kind']) for d in c['docs'] if d['active'] for p in d['pages']]))
    c.pop('signed',None)
    c['draft']=''
def seed(s,h):
    s.update(empty());s['start']=today().isoformat()
    for i in range(30):
        pkg='DEMO-B' if i%2 else 'DEMO-A'
        ref='RB-'+str(1042+i);amt=32000+i*750
        c=new(ref,pkg,amt,cohort='Practice' if i<10 else 'Held-out')
        fault=i%5
        attach(c,h,sample(types[0],ref,pkg,amount=amt))
        kind=types[1+i%2]
        if fault!=1:attach(c,h,sample(kind,ref,pkg,'2026-11-13' if fault in [0,2] else '2026-11-12',amt))
        c['signature']=fault in [3,4]
        if i%2==0 and i!=0:attach(c,h,sample('Procedure note',ref,pkg,amount=amt))
        c['reference']=(['missing-'+kind] if fault==1 else ['mismatch-Discharge'] if fault in (0,2) else [])+(['missing-Procedure note'] if i==0 else [])+(['signature'] if fault<3 else [])
        if i<10:
            run(c,s)
            if i==2:c.update(query='Please reconcile the dates in the packet.',due='2026-12-30T10:00')
            if i in (4,9):c['events']=[dict(at=now(),outcome='Approved, unpaid',reason='Funding delay')]
        s['cases'].append(c)
    audit(s,'System','Loaded 30 fictional packets')
def init():
    with db.begin() as con:
        con.exec_driver_sql('CREATE TABLE IF NOT EXISTS pilot (hospital VARCHAR(60) PRIMARY KEY,payload TEXT NOT NULL)')
        con.exec_driver_sql('CREATE TABLE IF NOT EXISTS sessions (token VARCHAR(100) PRIMARY KEY,hospital VARCHAR(60),role VARCHAR(32),expires BIGINT)')
        for h in ['Practice','Evaluation']:
            con.execute(text('INSERT INTO pilot VALUES (:h,:p) ON CONFLICT DO NOTHING'),dict(h=h,p=json.dumps(empty())))
    with store('Practice') as s:
        if not s['audit']:seed(s,'Practice')
def worker():
    while True:
        time.sleep(.65)
        for h in ['Practice','Evaluation']:
            try:
                with store(h) as s:
                    if not s['jobs']:continue
                    j=s['jobs'][0].copy()
                path=root/h/j['id']/'pending'
                try:
                    raw=path.read_bytes()
                    parsed=read(raw)
                except Exception as error:
                    print('Document processing error:',type(error).__name__,flush=True)
                    parsed=None
                with store(h) as s:
                    if not s['jobs'] or j!=s['jobs'][0]:continue
                    c=case(s,j['id'])
                    if parsed is None:
                        if j['attempt']<1:s['jobs'][0]['attempt']+=1;continue
                        c['status']='Processing failed';audit(s,'Worker','Extraction failed',c['ref'])
                    else:
                        attach(c,h,raw,j['replace'],parsed);run(c,s)
                        audit(s,'Worker','Processed document',c['ref'])
                    s['jobs'].pop(0)
            except Exception as e:print(type(e).__name__,flush=True)
@asynccontextmanager
async def lifespan(app):
    init()
    if os.getenv('WORKER','local')=='local':threading.Thread(target=worker,daemon=True).start()
    yield
app=FastAPI(lifespan=lifespan)
@app.middleware('http')
async def headers(req:Request,call_next):
    if req.method=='POST' and req.headers.get('x-prai')!='1':return Response(status_code=403)
    out=await call_next(req)
    if req.url.path.startswith('/api'):out.headers['Cache-Control']='no-store'
    out.headers['X-Content-Type-Options']='nosniff'
    return out
def auth(req):
    with db.connect() as con:
        r=con.execute(text('SELECT hospital,role FROM sessions WHERE token=:t AND expires>:n'),dict(t=req.cookies.get('sid',''),n=int(time.time()))).first()
    require(r,'Please sign in',401);return r
@app.post('/api/login')
def login(body:dict,response:Response):
    h,r=body['hospital'],body['role']
    require(h in ['Practice','Evaluation'] and r in ['Billing','Reviewer','Admin','Support'] and secrets.compare_digest(body['password'].encode(),os.getenv('PRAI_PASSWORD','demo7').encode()),'Invalid login')
    token=uid()+uid()
    with db.begin() as con:con.execute(text('INSERT INTO sessions VALUES (:t,:h,:r,:e)'),dict(t=token,h=h,r=r,e=int(time.time())+28800))
    response.set_cookie('sid',token,httponly=True,samesite='strict')
    return True
@app.post('/api/logout')
def logout(req:Request,response:Response):
    with db.begin() as con:con.execute(text('DELETE FROM sessions WHERE token=:t'),dict(t=req.cookies.get('sid','')))
    response.delete_cookie('sid');return True
def case(s,id):
    c=next((x for x in s['cases'] if x['id']==id),None)
    require(c,'Case unavailable',404);return c
def clean(s):
    out=copy.deepcopy(s);out.pop('jobs')
    for c in out['cases']:
        c.pop('reference',None)
        if regions.supported(c):c['source']=regions.info(c);c['spec']=regions.pack(c)
    return out
@app.get('/api/catalogue/{region}')
def catalogue(req:Request,region:str):
    _,r=auth(req);require(r!='Support')
    require(region in ('IN','BR','UP'),'No index for this region',404)
    return list(regions.CAT['BR' if region=='BR' else 'UP'].values())
@app.get('/api/state')
def state(req:Request):
    h,r=auth(req)
    with store(h) as s:
        result=clean(s) if r!='Support' else dict(tickets=s['tickets'])
        if r!='Support':result.update(profiles=regions.sources,regional=regions.sets,packs=PACKS,policy=dict(url=policy.SOURCE,version=policy.VERSION,scope=policy.SCOPE),kinds=list(examples))
        return dict(**result,hospital=h,role=r,day=day(s),metrics={k:metrics([c for c in s['cases'] if c['cohort']==k]) for k in ['Practice','Held-out','Shadow']} if r!='Support' else {})
@app.get('/api/page/{id}/{pid}')
def page(req:Request,id:str,pid:str):
    h,r=auth(req);require(r!='Support')
    with store(h) as s:require(any(p['id']==pid for d in case(s,id)['docs'] for p in d['pages']))
    return FileResponse(root/h/id/pid,media_type='image/png')
def ready(c,s):
    require(1<=day(s)<=7,'Start the pilot or reset the demo clock',409)
    require(c['status']!='Processing','Processing in progress',409)
    require(c['cohort']!='Held-out' or s['frozen'],'Freeze rules before testing held-out cases',409)
    require(c['cohort']=='Practice' or 'locked' in c or not c['runs'],'Lock predictions first',409)
@app.post('/api/upload/{id}')
def upload(req:Request,id:str,file:UploadFile,replace:str=Form('')):
    h,r=auth(req);require(r!='Support')
    raw=file.file.read(10_000_001)
    require(len(raw)<=10_000_000 and raw.startswith((b'%PDF',b'\x89PNG',b'\xff\xd8')),'Use PDF, JPEG or PNG up to 10 MB',400)
    with store(h) as s:
        c=case(s,id);ready(c,s)
        require(not any(d['active'] and d['hash']==hashlib.sha256(raw).hexdigest() for d in c['docs']),'Duplicate document',409)
        path=root/h/id;path.mkdir(parents=True,exist_ok=True);(path/'pending').write_bytes(raw)
        c.update(status='Processing',signature=False,draft='',findings=[],confirmed={},checklist=[]);c.pop('corrected',None);c.pop('signed',None)
        s['jobs'].append(dict(id=id,attempt=0,replace=replace));audit(s,r,'Queued upload',c['ref'])
    return True
@app.post('/api/action')
def action(req:Request,b:dict):
    h,r=auth(req);a=b['action'];admin=r=='Admin';review=r in ['Admin','Reviewer']
    with store(h) as s:
        if a=='respond':
            require(r=='Support')
            t=next((x for x in s['tickets'] if x['id']==b['ticket']),None)
            require(t and b['status'] in ['Acknowledged','Assigned to Pratyush','Resolved','Reopened'])
            t.update(status=b['status'],response=b['response'][:300],updated=now());audit(s,r,a+' '+t['status']);return True
        require(r!='Support')
        if a in ['reset','empty','start','clock','setup','freeze','rules','delete','day']:
            require(admin)
            if a in ['reset','empty']:
                shutil.rmtree(root/h,ignore_errors=True);s.update(empty())
                if a=='reset':seed(s,h)
            elif a=='delete':
                c=case(s,b['id']);require(c['status']!='Processing')
                s['cases'].remove(c);shutil.rmtree(root/h/c['id'],ignore_errors=True)
            elif a=='start':
                require(not s['start']);s['start']=today().isoformat()
            elif a=='clock':s['clock']=max(0,min(8,int(b['offset'])))
            elif a=='setup':
                for k in ['team','goal','reviewer']:s[k]=b[k][:250]
                s['limit']=min(50,max(len(s['cases']),int(b['limit']),1))
            elif a=='day':s['days'][str(b['day'])]=b['note'][:500]
            elif a=='freeze':s['frozen']=True
            elif a=='rules':
                require(not s['frozen'] and b['kind'] in types and b['package'] in RULE['packages'])
                ls=s['rule']['packages'][b['package']]['Final']
                if b['kind'] in ls:ls.remove(b['kind'])
                else:ls.append(b['kind'])
                require(ls,'Need one required document',400)
                s['rule']['version']='Demo '+uid()[:6]
                for c in s['cases']:
                    if not regions.supported(c) and c['status'] in ['Ready','In review','Needs attention']:run(c,s)
            audit(s,r,a);return True
        require(1<=day(s)<=7,'Pilot inactive',409)
        if a=='walk':
            require(len(s['cases'])<s['limit'],'Case cap reached',409)
            code=b['package'];stage=b['stage']
            j=b.get('region','KL');require(j in regions.sets and code in regions.sets[j] and stage in ('Final','Pre-auth'))
            c=new(j+'-'+''.join(secrets.choice('23456789') for _ in range(8)),code,32000,stage,service={'BR':'2025-02-20','AS':'2026-11-10'}.get(j,'2020-08-20'),region=j)
            for k in regions.pack(c)[stage][:-1]:attach(c,h,sample(k,c['ref'],code))
            run(c,s);s['cases'].insert(0,c);audit(s,r,'Historical checklist rehearsal',c['ref']);return [c['id']]
        if a=='create':
            require(0<len(b['rows'])<=s['limit']-len(s['cases']),'Case cap exceeded',409)
            ids=[]
            for row in b['rows']:
                require(set(row)-{'region'}=={'ref','stage','amount','package','cohort','service'} or set(row)=={'ref','package','amount'},'Check metadata columns',400)
                c=new(**row)
                require(all(x['ref']!=c['ref'] for x in s['cases']),'Duplicate reference '+c['ref'],409)
                s['cases'].insert(0,c);ids.append(c['id']);audit(s,r,a,c['ref'])
            return ids
        c=case(s,b['id'])
        if a=='help':
            require(b['category'] in ['OCR failure','Rule clarification','Technical issue'])
            s['tickets'].insert(0,dict(id=uid()[:8],category=b['category'],status='Open',updated=now(),response=''))
        elif a=='timer':
            if c.get('timer'):
                mode,start=c.pop('timer');c['times'][mode]=c['times'].get(mode,0)+round(time.time()-start,2)
            else:
                require(b['mode'] in ['Manual','Assisted']);c['timer']=[b['mode'],time.time()]
        elif a=='notes':
            require(b['owner'] in ['Billing','Reviewer','Clinical reviewer'])
            c.update(**{k:b[k][:2000] for k in ['owner','notes','query','due','draft']})
        elif a=='lock':
            require(c['runs'] and 'locked' not in c and c['status'] in ['In review','Needs attention'])
            c['locked']=[f['id'] for f in c['findings']]
        elif a=='score':
            require(review and 'locked' in c and 'truth' not in c)
            if b.get('reveal'):require('reference' in c,'No seeded reference. Enter independent labels.',400);c['truth']=c['reference']
            else:c['truth']=list(set(x.strip() for x in b['labels'].split(',') if x.strip()))
        elif a=='outcome':
            require(review and (c['cohort']=='Practice' or 'locked' in c))
            c['events'].append(dict(at=now(),**{k:str(b[k])[:200] for k in ['outcome','reason','source','approved','paid','deducted']}))
        elif a=='dismiss':
            require(review and c['status']=='Needs attention' and (c['cohort']=='Practice' or 'locked' in c))
            issue=next((f for f in c['findings'] if f['id']==b['issue']),None)
            require(issue and issue['id'] in ('amount','mismatch-Admission','mismatch-Discharge') and len(b['reason'].strip())>=8,'Document the evidence for this false alert',400)
            c.setdefault('dismissed',[]).append(dict(issue=issue['id'],actor=r,reason=b['reason'][:300],at=now()))
            c['runs'][-1]['dismissals']=c['dismissed']
            c['findings'].remove(issue)
            if not c['findings']:c['status']='In review'
        elif a=='sign':
            require(review)
            require(review and c['status']=='In review' and not c['findings'],'Resolve outstanding checks first',409)
            c.update(status='Ready',signed=now())
        elif a=='corrected':
            require(review and c['status']=='Ready');c['corrected']=True
        else:
            ready(c,s)
            require(c['status']!='Processing failed' or a=='retry','Retry or supply a readable replacement',409)
            if a=='field':
                p=next((p for d in c['docs'] if d['active'] for p in d['pages'] if p['id']==b['page']),None)
                require(p and b['kind'] in examples and b['reason'].strip(),'Classification and reason required',400)
                require(all(str(b['fields'].get(k,'')).strip() for k in p.get('ambiguous',[])),'Resolve ambiguous fields before verification',400)
                for k in ['Admission','Discharge']:
                    if b['fields'].get(k):
                        try:dt.date.fromisoformat(b['fields'][k])
                        except ValueError:raise HTTPException(400,'Use YYYY-MM-DD dates')
                c['confirmed']={}
                p.update(ambiguous=[],kind=b['kind'],fields={k:str(b['fields'].get(k,''))[:100] for k in keys},verified=True,reason=b['reason'][:200]);c['signature']=False
            elif a=='evidence':
                require(review and regions.supported(c))
                k=b['kind']
                require(k in regions.pack(c)[c['stage']])
                p=next((p for d in c['docs'] if d['active'] for p in d['pages'] if p['id']==b['page']),None)
                require(p and p['verified'] and p['text'].strip() and p['kind']!='Unknown','Confirm the page transcription and classification first',409)
                require(len(b['reason'].strip())>=5,'Record the evidence reviewed',400)
                c.setdefault('confirmed',{})[k]=dict(page=p['id'],actor=r,reason=b['reason'][:200],at=now())
            elif a=='unverify':
                require(review);c.get('confirmed',{}).pop(b['kind'],None)
            elif a=='verify':c['signature']=True
            elif a=='retry':
                require(c['status']=='Processing failed');s['jobs'].append(dict(id=c['id'],attempt=0,replace=''));c['status']='Processing'
            else:require(a=='run' and c['status']!='Processing failed')
            if c['status']!='Processing':run(c,s)
        c['updated']=now();audit(s,r,a,c['ref']);return True
@app.get('/api/packet/{id}')
def packet(req:Request,id:str):
    h,r=auth(req);require(r!='Support')
    with store(h) as s:
        c=case(s,id);require(regions.supported(c))
        f=io.BytesIO()
        with zipfile.ZipFile(f,'w') as z:
            for k in regions.pack(c)[c['stage']]:
                z.writestr(k+'.pdf',sample(k,c['ref'],c['package'],amount=c['paise']//100))
            z.writestr('Scan - '+k+'.png',sample(k,c['ref'],c['package'],amount=c['paise']//100,scan=True))
        return download(f.getvalue(),c['ref']+'.zip')
@app.get('/api/samples')
def samples(req:Request):
    h,r=auth(req);require(r!='Support')
    f=io.BytesIO()
    with zipfile.ZipFile(f,'w') as z:
        for k in types[:3]:
            z.writestr(k+'.pdf',sample(k,'RB-1042','DEMO-A'))
        z.writestr('Corrected scan.png',sample('Lab report','RB-1042','DEMO-A',scan=True))
        z.writestr('template.csv','ref,package,amount,stage,cohort,service\nRB-2000,DEMO-A,32000,Final,Practice,2026-11-10\n')
    return download(f.getvalue(),'samples.zip')
def download(raw,name):
    return Response(raw,headers={'Content-Disposition':'attachment; filename='+name},media_type='application/'+('pdf' if name.endswith('.pdf') else 'octet-stream'))
@app.get('/api/report')
def report(req:Request,group:str='Practice',fmt:str='pdf',id:str=''):
    h,r=auth(req);require(r!='Support')
    with store(h) as s:
        rows=[['PRAI',h,'Synthetic evaluation only'],['Generated UTC',now()],['Checklist',s['rule']['version']],['Pilot start',s['start']],['Goal',s['goal']]]
        if id:
            c=case(s,id)
            if regions.supported(c):
                src=regions.info(c);rows[2]=['Checklist',src['version']]
                rows+=[['Code',c['package'],'Section',regions.pack(c)['section']],[src['scope']],[src['url']],[src.get('correction','')]]
                rows+=[[x['kind'],x['status'],c.get('confirmed',{}).get(x['kind'],{}).get('reason','')] for x in c.get('checklist',[])]
            rows+=[['Case',c['ref'],c['stage'],c['status']],['Staff sign-off',c.get('signed','Pending')],['Draft',c['draft']]]
            rows+=[[f['id'],f['msg']] for f in c['findings']]
            rows+=[[p['kind'],p['number'],str(p['fields'])] for d in c['docs'] if d['active'] for p in d['pages']]
        else:
            cs=[x for x in s['cases'] if x['cohort']==group]
            if any(regions.supported(c) for c in cs): rows+=[[v] for v in sorted({regions.info(c)['version'] for c in cs if regions.supported(c)})]
            rows+=[['Cohort',group],['Excluded other cohorts',len(s['cases'])-len(cs)]]+list(metrics(cs).items())
            rows+=[['Open findings',sum(len(c['findings']) for c in cs)],['No outcome recorded',sum(not c['events'] for c in cs)]]
            for i,c in enumerate([x for x in cs if x['runs'] and x['runs'][0]['issues']][:2]):
                f=c['runs'][0]['issues'][0];rows.append(['Example '+str(i+1),f['msg'],str(len(f['pages']))+' linked pages',c['status']])
            rows+=list(s['days'].items())
        rows+=[['Limitations','Selected fictional samples. Unlabelled cases excluded from accuracy. No guarantee of approval or savings.'],['Next step','Review missed findings and false alerts with billing staff.']]
        if fmt=='csv':
            f=io.StringIO();w=csv.writer(f)
            for row in rows:w.writerow([("'"+str(x)) if str(x).lstrip().startswith(('=','+','-','@')) else x for x in row])
            return download(f.getvalue().encode(),'PRAI.csv')
        doc=pdf.open();y=999
        for row in rows:
            for line in textwrap.wrap('   |   '.join(str(x) if x is not None else 'Unavailable' for x in row),83):
                if y>770:
                    p=doc.new_page();p.insert_text((42,50),'PRAI    /    '+('Claim readiness' if id else 'Pilot results'),fontsize=20,color=(0,.34,.33));y=90
                p.insert_text((42,y),line,fontsize=10);y+=17
            y+=4
        return download(doc.tobytes(),'PRAI.pdf')
if Path('out').exists():app.mount('/',StaticFiles(directory='out',html=True))
