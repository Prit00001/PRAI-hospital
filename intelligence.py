"""Small offline nearest-neighbour classifier. Scores are text similarity, not probabilities."""
import re, math, datetime
from collections import Counter
examples={
 'Clinical notes':['clinical notes','clinical record','medical history and examination'],
 'Inpatient record':['inpatient record','inpatient case papers','indoor case paper','ICP'],
 'Procedure note':['procedure note','operation notes','operative report','surgical notes','operative notes','operation record'],
 'Admission note':['admission note','admission assessment'],
 'Discharge summary':['discharge summary','discharge report','discharge card','hospital discharge letter'],
 'Implant invoice':['implant invoice','implant bill'],
 'Lab report':['lab report','laboratory report','pathology results'],
 'Drug invoice':['drug invoice','thrombolytic invoice','thrombolytic drug bill'],
 'ECG':['ECG','electrocardiogram','EKG report'],
 'Echocardiogram':['echocardiogram','2d echo','two dimensional echo','echocardiography'],
 'Coronary angiography':['coronary angiography','coronary angiogram','CAG report'],
 'Cardiac markers':['troponin','CPK MB','cardiac enzymes','cardiac biomarkers','cardiac markers'],
 'Biochemistry':['routine biochemistry','biochemistry panel','biochemistry'],
 'Chest radiograph':['chest x ray','xray chest','chest radiograph','CXR'],
 'Stent barcode':['stent barcode','coronary stent label'],
 'Pump barcode':['pump barcode','IABP barcode','intra aortic balloon pump label'],
 'Lens barcode':['lens barcode','intraocular lens label','IOL barcode','IOL sticker'],
 'Ocular biometry':['A scan','ocular biometry','A scan biometry'],
 'Slit lamp':['slit lamp examination','slit lamp report','slit lamp'],
 'Blood pressure':['BP record','blood pressure','BP chart'],
 'Glucose results':['glucose results','blood sugar','blood glucose']
}
def norm(t):return ' '.join(re.findall('[a-z0-9]+',t.lower()))
def grams(t):
    s=' '+norm(t)+' '
    return Counter(s[i:i+3] for i in range(len(s)-2))
corpus=[(k,grams(e)) for k,values in examples.items() for e in values]
df=Counter(g for _,row in corpus for g in row)
def vector(row):
    v={g:n*(1+math.log((len(corpus)+1)/(df[g]+1))) for g,n in row.items()}
    length=math.sqrt(sum(n*n for n in v.values())) or 1
    return {g:n/length for g,n in v.items()}
training=[(k,vector(row)) for k,row in corpus]
def classify(text):
    scores={}
    for line in text.splitlines()[:80]:
        if not 2<=len(line.strip())<=140 or re.search(r'(?i)\b(no|pending|missing|unavailable|absent|awaited|without|not|required)\b',line):continue
        v=vector(grams(line))
        for k,ref in training:
            score=sum(n*v.get(g,0) for g,n in ref.items())
            if score>scores.get(k,(-1,''))[0]:scores[k]=(score,line)
    signals={k:{'similarity':round(min(score,1),3),'line':line} for k,(score,line) in sorted(scores.items(),key=lambda x:-x[1][0]) if score>=.65}
    return next(iter(signals),'Unknown'),signals
labels={'Case ID':r'case\s*(?:id|no\.?|number)|claim\s*(?:id|no\.?|number)','Package':r'package(?: code)?|procedure code','Admission':r'admission(?: date)?|date of admission|doa','Discharge':r'discharge(?: date)?|date of discharge|dod','Amount':r'amount|total claim amount|claim amount','Implant':r'implant(?: used)?'}
def extract(text):
    fields={};ambiguities=[];evidence={}
    for k,label in labels.items():
        for match in re.finditer(r'(?im)^[ \t]*(?:'+label+r')[ \t]*(?:[:=]| - )[ \t]*([^\r\n]+)',text):
            value=match[1].strip()[:100]
            evidence.setdefault(k,[]).append(match[0].strip()[:150])
            if k in ('Case ID','Package'):value=value.upper()
            if k in ('Admission','Discharge'):
                try:
                    if re.fullmatch(r'\d{4}[-/]\d\d[-/]\d\d',value):value=datetime.date.fromisoformat(value.replace('/','-')).isoformat()
                    elif re.fullmatch(r'\d{1,2}[-/]\d{1,2}[-/]\d{4}',value) and int(re.split('[-/]',value)[0])>12:
                        value=datetime.datetime.strptime(value.replace('/','-'),'%d-%m-%Y').date().isoformat()
                    else:raise ValueError()
                except ValueError:ambiguities.append(k)
            if k=='Amount':
                value=re.sub(r'^(?:INR|Rs\.?|₹)\s*','',value,flags=re.I)
                if re.fullmatch(r'(?:\d+|\d{1,3}(?:,\d{2})*,\d{3}|\d{1,3}(?:,\d{3})+)(?:\.00)?',value):value=value.replace(',','').removesuffix('.00')
                else:ambiguities.append(k)
            if k in fields and fields[k]!=value:ambiguities.append(k)
            fields[k]=value
    for k in ambiguities:fields.pop(k,None)
    return fields,sorted(set(ambiguities)),evidence
