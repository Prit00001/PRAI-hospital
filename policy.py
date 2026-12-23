"""Historical, deliberately isolated SHA Kerala document crosswalk for rehearsal."""
SOURCE = 'https://sha.kerala.gov.in/wp-content/uploads/2020/08/Circular_STG_Hospitals_18082020.pdf'
VERSION = 'KL · KASP / AB PM-JAY · 64(1)/2020/HNQA/SHA · 18 Aug 2020'
SCOPE = 'Kerala historical exercise only. Confirm current state, provider and TMS requirements independently. No eligibility or clinical determination.'
base = ['Clinical notes','ECG','Echocardiogram']
biochem = ['Cardiac markers','Biochemistry']
angio = ['Coronary angiography']
heart = base+['Chest radiograph']
surgery = ['Inpatient record','Procedure note','Discharge summary']
eye = ['Clinical notes','Ocular biometry','Slit lamp','Blood pressure','Glucose results']
lens = ['Procedure note','Discharge summary','Lens barcode']
def spec(section,name,pre,final):
    return {'section':section,'name':name,'Pre-auth':pre,'Final':final}
PACKS = {
    'MC011A':spec(4,'PTCA with diagnostic angiogram',base+angio+biochem,surgery+['Stent barcode']),
    'MC020A':spec(5,'Systemic thrombolysis for MI',base+biochem,['Inpatient record','Discharge summary','Drug invoice']),
    'SV004A':spec(6,'Coronary bypass surgery',heart+angio+biochem,surgery),
    'SV032A':spec(7,'Postoperative low output with IABP',heart,surgery+['Pump barcode']),
    'SE020A':spec(8,'Phaco with foldable hydrophobic acrylic IOL',eye,lens),
    'SE020B':spec(9,'Small-incision cataract surgery with non-foldable IOL',eye,lens)
}
DETAIL={
    'Clinical notes':'Review the clinical documentation for this case.',
    'Cardiac markers':'Check for troponin I or T. Use CPK-MB evidence only if troponin is unavailable.',
    'Biochemistry':'Check haemogram, urea, creatinine, electrolytes, glucose, fasting lipids, liver panel and urine testing.',
    'Echocardiogram':'Confirm the two-dimensional echo report.',
    'Glucose results':'Check fasting, post-meal and random results.',
    'Ocular biometry':'Check the A-scan record.',
    'Slit lamp':'Verify the examination report.',
    'Lens barcode':'Match the barcode to the implanted intraocular lens.',
    'Stent barcode':'Match every implanted stent to its barcode. If none was used, document this for manual review.',
    'Pump barcode':'Verify the barcode of the balloon pump used.',
    'Drug invoice':'Confirm that the invoice identifies the thrombolytic used.',
    'Discharge summary':'Verify the detailed discharge record.',
    'Procedure note':'Check the operative or intervention record.',
    'Inpatient record':'Check the inpatient case papers (ICP).'
}
SPECIAL={('MC011A','Procedure note'):'Check for documented flow after the procedure.',
         ('MC020A','Inpatient record'):'Verify inpatient notes describe thrombolysis.',
         ('SV032A','Inpatient record'):'Have the hospital reviewer confirm documentation of poor haemodynamics and high inotrope use.'}
def evaluate(c):
    code=c['package']
    import regions
    pack=regions.pack(c)
    needed=pack[c['stage']]
    pages=[p for d in c['docs'] if d['active'] for p in d['pages']]
    findings=[];rows=[]
    def add(key,msg,ps,level='Review'):
        findings.append(dict(id=key,msg=msg,pages=[p['id'] for p in ps],level=level))
    for p in pages:
        f=p['fields']
        if not p['text'].strip():add('blank-'+p['id'],'Unreadable evidence. Replace the page.',[p],'Blocker')
        if p['kind']=='Unknown' or not p['verified']:add('verify-'+p['id'],'Verify page type and transcription.',[p])
        for k,expected in [('Case ID',c['ref']),('Package',code)]:
            if f.get(k) and f[k].upper()!=expected:add('metadata-'+k+p['id'],'PRAI check · reconcile '+k,[p],'Blocker')
        if p.get('ambiguous'):add('ambiguous-'+p['id'],'PRAI check · review conflicting or ambiguous fields: '+', '.join(p['ambiguous']),[p])
    for k in ['Admission','Discharge']:
        group=[p for p in pages if p['fields'].get(k)]
        if len({p['fields'][k] for p in group})>1:add('date-'+k,'PRAI check · conflicting '+k.lower()+' dates',group,'Blocker')
    for k in needed:
        candidate=[p for p in pages if p['kind']==k or k in p.get('signals',[])]
        matches=[p for p in pages if p['id']==c.get('confirmed',{}).get(k,{}).get('page') and p['verified'] and p['text'].strip()]
        status='Verified' if matches else 'Candidate' if candidate else 'Unmatched'
        rows.append(dict(kind=k,detail=regions.detail(c,k,SPECIAL.get((code,k),DETAIL.get(k,'Verify the report belongs to this case.'))),status=status,candidates=[p['id'] for p in candidate]))
        if not matches:add(code+'-'+k,('Verify evidence for ' if candidate else 'Locate or supply ')+k,candidate,'Review' if candidate else 'Blocker')
    c['checklist']=rows
    return findings
