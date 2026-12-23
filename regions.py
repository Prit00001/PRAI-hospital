"""Versioned, scoped training checklists. No rate, admissibility or eligibility decisions."""
import json
from pathlib import Path
from policy import PACKS,VERSION,SCOPE,SOURCE,spec
from intelligence import examples
CAT=json.loads(Path('catalogue.json').read_text())
UP='https://www.sachis.in/assets/HBP-2022.pdf'
STG='https://sachis.in/stg'
BR='https://biswass.bihar.gov.in/pages/Downloads.aspx'
ORDER='https://biswass.bihar.gov.in/Documents/Lt_434.pdf'
CORRECTION='https://biswass.bihar.gov.in/Documents/Lt_437.pdf'
NATIONAL='https://www.pib.gov.in/PressReleasePage.aspx?PRID=2290623&lang=1&reg=22'
BASE='NHA Set 1 · MEDCO v1.1 · June 2020'
sources={
'IN':dict(name='National',version=BASE,url=STG,master=NATIONAL,scope='Partial HBP 2022 index from the UP-hosted master. National guidance only. Verify the current state and TMS checklist.'),
'UP':dict(name='Uttar Pradesh',version='UP SACHIS · '+BASE,url=STG,master=UP,scope='NHA guidance published by SACHIS. Confirm later UP orders and the live TMS checklist before use.'),
'BR':dict(name='Bihar',version='BSSS · HBP 2022 · Tier 2',url=BR,master=BR,scope='Tier 2 source only. Tier 3 unavailable. Confirm the latest Bihar requirements in TMS.'),
'KL':dict(name='Kerala',version=VERSION,url=SOURCE,master=SOURCE,scope=SCOPE)}
def info(c):
    j=c.get('region','KL');s=sources[j].copy()
    if j=='BR' and c['package'] in ['SE020A','SE020B']:
        s.update(version=s['version']+' + letters 434/437 · 17 Feb 2025',url=ORDER,correction=CORRECTION,
                 scope='Bihar cataract · Letter 437 corrects the admission photo to show the affected area. Review geotags, timestamps, lens quality and the 30-case limit per theatre per surgeon per day against HEM manually.')
    return s
def make(code,pre,final):
    return spec('MEDCO',CAT['UP'][code]['name'],pre,final)
img=['Procedure image']
op=['Procedure note','Discharge summary']
card=['Clinical notes','ECG','Echocardiogram']
enz=['Cardiac markers','Biochemistry']
pic=['Patient photo']
ch=['Chest radiograph']
ang=['Coronary angiography']
echo=['Post-op echo']
knee=['Clinical notes','Knee imaging']
kr=['Post-op photo','Knee implant X-ray','Implant proof']+op
mit=['Clinical notes','Echo and Doppler']
renal=['Clinical notes','Renal panel','Treatment plan']
eye=['Clinical notes','Ocular biometry','Slit lamp','Affected area photo','Blood pressure','Glucose results']
treatment=['Inpatient record','Treatment details','Discharge summary','Investigation reports']
history=['Clinical notes','Admission note','Investigation reports','Treatment plan']
national={
'MC011A':make('MC011A',card+ang+enz+pic,img+['Post-stent angiogram','ECG','Cardiac markers']+op+['Stent barcode']),
'MC020A':make('MC020A',card+enz+pic,img+['ECG','Cardiac markers']+op+['Drug invoice']),
'SV004A':make('SV004A',card+ch+ang+enz+pic,img+['Incision photo']+echo+['Cardiac markers']+op+ch),
'SV032A':make('SV032A',card+ch+pic,img+echo+op+['Pump barcode','Chest radiograph','Inpatient record']),
'MG045A':make('MG045A',renal,['Inpatient record','Discharge summary','Dialysis chart','Investigation reports']),
'SG094A':make('SG094A',renal,['Inpatient record','Discharge summary']),
'MC005A':make('MC005A',mit,op+echo+['Balloon proof']),
'SV008A':make('SV008A',mit,op+echo),
'SB039A':make('SB039A',knee,['Inpatient record']+kr),
'SB039B':make('SB039B',knee+['Existing implant X-ray'],['Inpatient record']+kr),
**{k:make(k,eye,img+op+['Lens barcode']) for k in ['SE020A','SE020B']}}
bihar={
'MC011A':make('MC011A',['ECG','Echocardiogram']+ang,op+['Procedure image','Post-stent angiogram','Stent barcode']),
'MC020A':make('MC020A',['ECG','Cardiac markers'],['Echocardiogram','ECG','Troponin T','Drug invoice']),
'SV004A':make('SV004A',['Echocardiogram']+ang,op),
'SV032A':make('SV032A',['Clinical notes','Treatment plan'],op),
'MC005A':make('MC005A',['Clinical notes','Treatment plan','Echocardiogram'],op+echo+['Procedure image','Balloon proof']),
'SV008A':make('SV008A',mit,op),
'SG094A':make('SG094A',['Clinical notes','Renal panel'],['Post-op photo']+op),
**{k:make(k,history,treatment) for k in ['MG045A','MG072C','MG072D']},
**{k:make(k,knee,kr) for k in ['SB039A','SB039B']},
**{k:make(k,eye,img+op+['Lens barcode','Implant invoice','Implant sticker']) for k in ['SE020A','SE020B']}}
for key,v in bihar.items():v['section']='Tier 2 / '+key
assam_url='https://atalamritabhiyan.assam.gov.in/information-services/'
master=assam_url+'pmjay-package-master'
directory=assam_url+'detail/pmjaymmjay-hospitals'
aaa=assam_url+'detail/aaa-hospitals'
pre_as=['Blood count','Liver function','Renal function','Random glucose','CT staging','Pathology or FNAC','CA 19-9']
post_as=['Drug barcode','Investigation reports','Discharge summary','Transfusion slips','Chemotherapy chart']
assam={k:spec(k,v,pre_as,post_as) for k,v in {
'MO018F':'Pancreatic cancer · capecitabine and gemcitabine',
'MO019A':'Gallbladder cancer or cholangiocarcinoma · capecitabine'}.items()}
sources['AS']=dict(name='Assam · AB-PMJAY',version='Assam · AB-PMJAY · Oncology sample',url=master,master=directory,scope='Assam package master excerpt. Verify current codes, provider permissions and applicable documents with the claims desk. Fictional claim with transfusion. No coverage decision.')
sets={'AS':assam,'IN':national,'UP':national,'BR':bihar,'KL':PACKS}
def pack(c):return sets[c.get('region','KL')][c['package']]
def supported(c):return c['package'] in sets.get(c.get('region','KL'),{})
notes={
'Ocular biometry':'Verify both A-scan and keratometry.',
'Procedure image':'Verify a dated, time-stamped intra-procedure still.',
'Patient photo':'Verify the required patient photograph in the approved system.',
'Affected area photo':'Check the affected area and full-face evidence under the historical NHA checklist.',
'Knee imaging':'Check radiograph or CT, patient ID, date and side. Verify the indication in clinical notes.',
'Existing implant X-ray':'Confirm the preoperative film shows the existing implant.',
'Knee implant X-ray':'Check the postoperative image for implant, ID, date and side.',
'Implant proof':'Verify the implant invoice or barcode.',
'Balloon proof':'Review the device invoice or barcode.',
'Coronary angiography':'Review report and stills documenting the blockage.',
'Post-stent angiogram':'Review images and report showing the stent and subsequent flow.',
'Post-op echo':'Verify the post-procedure echo report and relevant stills.',
'Inpatient record':'Verify inpatient documentation or applicable clinical notes.',
'Renal panel':'Confirm CBC, urea, creatinine, GFR and electrolytes. Check any monthly or quarterly chronic-care requirements with the reviewer.',
'Dialysis chart':'Check applicability with reviewer. For chronic dialysis review the chart-only exception for discharge documentation.',
'Echo and Doppler':'Review the detailed echo / Doppler report and planned treatment.',
'Investigation reports':'Verify all relevant investigations against the source checklist.'}
def detail(c,k,default):
    j=c.get('region','KL');code=c['package'];final=c['stage']=='Final'
    if j=='AS':
        return {'Blood count':'Check the CBC report.','Liver function':'Check LFT results.','Renal function':'Check RFT results.',
        'CT staging':'Review CECT of thorax, abdomen and pelvis.', 'Random glucose':'Review random blood sugar.',
        'Pathology or FNAC':'Review histopathology or fine needle aspiration cytology.',
        'CA 19-9':'Locate the CA 19-9 report.', 'Drug barcode':'Compare medicine labels against the recorded regimen.',
        'Chemotherapy chart':'Match the regimen chart and cycle to the case.',
        'Discharge summary':'Check the applicable inpatient or day-care summary.',
        'Investigation reports':'Review relevant laboratory, pathology and imaging reports.',
        'Transfusion slips':'This example includes a transfusion. Confirm applicability for other cases.'}.get(k,default)
    if j=='KL':return default
    eye_case=code in ('SE020A','SE020B')
    if j=='BR':
        if eye_case:
            return {'Affected area photo':'Letter 437 controls. Verify admission evidence of the affected part, geotag, date and time. Do not require a full-face image under the corrected clause.',
            'Procedure image':'Verify the procedure still includes case ID and date. Check geotag and timestamp manually.',
            'Clinical notes':'Review documented visual impairment and corrected visual acuity.',
            'Implant invoice':'Confirm lens invoice under letter 434, page 2.',
            'Implant sticker':'Check implant label and lens quality under letter 434.'}.get(k,notes.get(k,default))
        if code in ('MG045A','MG072C','MG072D'):
            return {'Admission note':'Verify admission vitals and examination findings.','Clinical notes':'Review the relevant history.','Investigation reports':'Review investigations performed and document applicability.'}.get(k,'Confirm the indicated evidence in the Bihar Tier 2 row.')
        return {'Cardiac markers':'Check CPK-MB, troponin I or T against the workbook.',
          'Drug invoice':'Confirm invoice or barcode for the thrombolytic.',
          'ECG':'Check serial tracings documenting MI.' if code=='MC020A' and not final else 'Check ECG evidence.',
          'Clinical notes':'Review the AV shunt indication.' if code=='SG094A' else 'Review the indication and planned management.',
          'Renal panel':'Check creatinine or renal function evidence.',
          'Echo and Doppler':'Check echo and/or Doppler evidence.',
          'Echocardiogram':'Include echo stills.' if code=='MC005A' else 'Confirm the echo report.',
          'Coronary angiography':'Verify report, stills of multiple obstructions and LVEF.' if code=='SV004A' else notes['Coronary angiography'],
          'Balloon proof':'Verify blade or balloon invoice.',
          'Procedure image':'Verify procedure stills with the operative record.',
          'Knee imaging':'Confirm radiograph or CT supporting the surgery.',
          'Knee implant X-ray':'Verify postoperative film showing the implant.',
          'Post-stent angiogram':'Check report documenting stent and flow after intervention.'}.get(k,notes.get(k,default))
    if final and k=='Chest radiograph':return 'Verify postoperative chest film showing sternal sutures.'
    if k=='Procedure image' and eye_case:return 'Confirm intra-procedure image with case identifier and date.'
    if k=='ECG' and final:return 'Review serial tracings for the appropriate period.'
    if k=='Inpatient record' and code=='SV032A':return default
    return notes.get(k,default)
for region in sets.values():
    for rule in region.values():
        for k in rule['Final']+rule['Pre-auth']:examples.setdefault(k,[k])

from intelligence import training,vector,grams
trained={key for key,_ in training}
training.extend((k,vector(grams(k))) for k in examples if k not in trained)
