from intelligence import classify,extract,examples
from vision import scan
from policy import PACKS,evaluate
import io, json, re, subprocess, datetime as dt, statistics, hashlib
from pathlib import Path
import pymupdf as pdf
from PIL import Image, ImageOps
Image.MAX_IMAGE_PIXELS=16000000
RULE=json.loads(Path('rules.json').read_text())
types=['Discharge summary','Lab report','Procedure note','Admission note','Implant invoice']
keys=['Case ID','Package','Admission','Discharge','Amount','Implant']
def sample(kind,ref,package,date='2026-11-12',amount=32000,scan=False):
    doc=pdf.open()
    p=doc.new_page(width=520,height=640)
    p.draw_rect((0,0,520,12),color=None,fill=(0,.42,.39))
    def line(x,y,t,size=12):p.insert_text((x,y),str(t),fontsize=size,color=(.09,.18,.28))
    line(36,57,'PRAI   /   PRACTICE DOCUMENT',13)
    line(36,116,kind,23)
    values=[ref,package,'2026-11-10',date,str(amount),'No']
    if not package.startswith('DEMO') and package!='Other':
        values=[ref,package,'2020-08-20','2020-08-22',str(amount),'Yes' if package!='MC020A' else 'No']
        if ref.startswith('BR-'):values[2:4]=['2025-02-20','2025-02-22']
        if package in ('MO018F','MO019A'):
            values[2:4]=['2026-11-10','2026-11-12']
            values[-1]='No'
        line(36,483,'Practice evidence only / '+kind+' / '+package,11)
        if 'barcode' in kind:line(36,505,'Mock label ID: TEST-'+ref,11)
    for i,(k,v) in enumerate(zip(keys,values)):
        line(36,180+46*i,k+': '+v,15)
    line(36,528,'Reviewer signature: demo only')
    line(36,595,'FICTIONAL SAMPLE     /     No clinical use',10)
    return p.get_pixmap(matrix=pdf.Matrix(2,2)).tobytes() if scan else doc.tobytes()
def read(raw):
    ispdf=raw.startswith(b'%PDF')
    if ispdf:
        doc=pdf.open(stream=raw,filetype='pdf')
        if doc.needs_pass or not 1<=len(doc)<=15:raise ValueError()
    else:
        im=Image.open(io.BytesIO(raw))
        if im.format not in ('PNG','JPEG') or im.width*im.height>16000000:raise ValueError()
        im=ImageOps.exif_transpose(im).convert('RGB')
    pages=[]
    for n in range(len(doc) if ispdf else 1):
        txt=''
        if ispdf:
            p=doc[n]
            scale=min(2,1900/max(p.rect.width,p.rect.height))
            pix=p.get_pixmap(matrix=pdf.Matrix(scale,scale))
            png=pix.tobytes('png')
            txt=p.get_text().strip()
        else:
            im.thumbnail((1900,1900))
            b=io.BytesIO();im.save(b,'PNG');png=b.getvalue()
        method='PDF text';lines=[]
        if len(txt)<30:
            txt,method,lines=scan(png)
        kind,signals=classify(txt)
        fields,ambiguous,evidence=extract(txt)
        pages.append((png,dict(kind=kind,fields=fields,original=dict(fields),text=txt[:12000],method=method,
            verified=method=='PDF text' and not ambiguous and signals.get(kind,{}).get('similarity',0)>=.9,
            signals=signals,lines=lines,ambiguous=ambiguous,evidence=evidence,number=n+1)))
    return pages

def check(c,rule):
    from regions import supported
    if supported(c):return evaluate(c)
    pages=[p for d in c['docs'] if d['active'] for p in d['pages']]
    found={}
    def flag(id,msg,src=[],level='Blocker'):
        found[id]=dict(id=id,msg=msg,pages=[p['id'] for p in src],level=level)
    need=rule['packages'].get(c['package'],{}).get(c['stage'])
    if not need or not rule['effective']<=c['service']<=rule['through']:
        flag('scope','Checklist unavailable — manual review required')
    else:
        need=list(need)
        if c['stage']=='Final' and any(p['fields'].get('Implant','').lower()=='yes' for p in pages):need.append('Implant invoice')
        for kind in need:
            if not any(p['kind']==kind for p in pages):flag('missing-'+kind,'Supply '+kind+' or check page classification')
    for i,p in enumerate(pages):
        f=p['fields']
        if not p['text'].strip():flag('blank-'+str(i),'Unreadable page. Replace the document.',[p])
        if p['kind']=='Unknown' or not p['verified']:flag('review-'+str(i),'Review OCR or classify page '+str(p['number']),[p],'Review')
        required=['Case ID','Package']
        if p['kind']=='Discharge summary':required+=['Admission','Discharge','Amount','Implant']
        if p['kind']=='Admission note':required+=['Admission']
        for key in required:
            if not f.get(key):flag('field-'+str(i)+key,'Verify missing '+key,[p])
        for key,val in [('Case ID',c['ref']),('Package',c['package'])]:
            if f.get(key) and f[key]!=val:flag('conflict-'+key,'Reconcile '+key+' with case details',[p])
        if f.get('Implant') and f['Implant'].lower() not in ['yes','no']:flag('implant','Check implant indicator',[p])
        for key in ['Admission','Discharge']:
            if f.get(key):
                try:dt.date.fromisoformat(f[key])
                except ValueError:flag('date-'+key,'Confirm ISO date for '+key,[p]);continue
                if key=='Discharge' and f.get('Admission','')>f[key]:flag('order','Discharge before admission',[p])
        if f.get('Amount') and p['kind']=='Discharge summary':
            if not re.fullmatch(r'\d{1,10}',f['Amount']) or int(f['Amount'])*100!=c['paise']:flag('amount','Check total against entered whole rupees',[p])
    for key in ['Admission','Discharge']:
        group=[p for p in pages if p['fields'].get(key)]
        if len({p['fields'][key] for p in group})>1:flag('mismatch-'+key,'Different '+key.lower()+' dates. Verify both sources.',group)
    if any(p['kind']=='Discharge summary' for p in pages) and not c['signature']:flag('signature','Hospital staff must verify signature presence',level='Review')
    return list(found.values())
def metrics(cases):
    tp=fp=fn=un=0
    for c in cases:
        if 'locked' not in c:continue
        if c.get('truth') is None:un+=1;continue
        a,b=set(c['locked']),set(c['truth'])
        tp+=len(a&b);fp+=len(a-b);fn+=len(b-a)
    def pct(x,y):return round(100*x/y,1) if y else None
    def med(k):
        times=[c['times'][k] for c in cases if c.get('times',{}).get(k) and not c.get('timer')]
        return round(statistics.median(times)/60,2) if times else None
    m,a=med('Manual'),med('Assisted')
    return dict(cases=len(cases),locked=sum('locked' in c for c in cases),unlabelled=un,correct=tp,falseAlerts=fp,missed=fn,precision=pct(tp,tp+fp),recall=pct(tp,tp+fn),manualMinutes=m,assistedMinutes=a,timeSavedPct=pct(m-a,m) if m and a else None,corrected=sum(bool(c.get('corrected')) for c in cases))
