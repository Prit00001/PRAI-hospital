'use client'
import React,{useEffect,useState} from 'react'
import {Activity,Building2,LayoutDashboard,Files,ClipboardList,ChartNoAxesCombined,LifeBuoy,LogOut,Plus,ArrowRight,FileText,TriangleAlert,Clock3,CheckCircle2,ChevronRight,Download,History,RotateCw,Search,ShieldCheck} from 'lucide-react'
const nav:any={Overview:LayoutDashboard,Claims:Files,'Scheme checklists':ShieldCheck,Queries:Clock3,Reports:ChartNoAxesCombined,Pilot:ClipboardList,Support:LifeBuoy,Audit:History}
const cohorts=['Practice','Held-out','Shadow'],kinds=['Discharge summary','Lab report','Procedure note','Admission note','Implant invoice'],keys=['Case ID','Package','Admission','Discharge','Amount','Implant']
const money=(v:number)=>'₹'+(v/100).toLocaleString('en-IN'),date=(v:any)=>new Date(v).toLocaleString('en-IN',{timeZone:'Asia/Kolkata',dateStyle:'medium',timeStyle:'short'})
const brand=<div className="brand"><span className="logo"><Activity size={23} strokeWidth={3}/></span>PRAI</div>
function tag(s:string){return <span className={'tag '+({'Ready':'teal','In review':'blue','Needs attention':'amber','Processing failed':'red'} as any)[s]}>{s}</span>}
function field(name:string,label:string,value:any='',opts?:string[]){return <label key={name}>{label}{opts?<select name={name} defaultValue={value}>{opts.map(v=><option key={v}>{v}</option>)}</select>:<input name={name} defaultValue={value}/>}</label>}
const form=(e:any)=>{e.preventDefault();return Object.fromEntries(new FormData(e.currentTarget))}
async function api(path:string,b?:any){
 const res=await fetch('/api/'+path,b?{method:'POST',headers:{'x-prai':'1',...(b instanceof FormData?{}:{'Content-Type':'application/json'})},body:b instanceof FormData?b:JSON.stringify(b)}:{})
 const x=await res.json().catch(()=>({detail:'Server error'}));if(!res.ok)throw Error(x.detail);return x
}
export default function Home(){
 const [s,S]=useState<any>(null),[view,V]=useState('Overview'),[id,I]=useState(''),[msg,M]=useState(''),[status,F]=useState('All statuses'),[q,Q]=useState(''),[group,G]=useState('All cohorts'),[page,P]=useState(0),[sort,T]=useState('Reference'),[csv,C]=useState(''),[busy,B]=useState('')
 const refresh=async()=>{try{let x=await api('state');S(x);if(x.role==='Support')V('Support')}catch(e:any){S(null)}}
 useEffect(()=>{refresh()},[])
 useEffect(()=>{if(!msg)return;let n=setTimeout(()=>M(''),4800);return()=>clearTimeout(n)},[msg])
 const processing=s?.cases?.some((c:any)=>c.status==='Processing')
 useEffect(()=>{if(processing){const t=setInterval(refresh,1200);return()=>clearInterval(t)}},[processing])
 function go(v:string,i=''){V(v);I(i);P(0);Q('');F('All statuses');G('All cohorts');window.scrollTo(0,0)}
 async function act(action:string,b:any={}){try{const j=await api('action',{action,id,...b});await refresh();M('Saved');if(action==='create'||action==='walk')go('Review',j[0]);if(['delete','empty','reset'].includes(action))go('Overview');return true}catch(e:any){M(e.message);return false}}
 const notice=msg&&<div role="status" className="notice" onClick={()=>M('')}>{msg}</div>
 if(!s)return <div style={{minHeight:'100vh',display:'grid',placeItems:'center',background:'#102b3c',padding:20}}><form className="panel flow" style={{width:'min(410px,95vw)',padding:34}} onSubmit={async e=>{try{await api('login',form(e));go('Overview');await refresh()}catch(e:any){M(e.message)}}}>{brand}<div><h1>Claims workspace</h1><small>Healthcare Intelligence · Azeel Technologies</small></div>{field('hospital','Demo workspace','Practice',['Practice','Evaluation'])}{field('role','Sign in as','Admin',['Admin','Billing','Reviewer','Support'])}<label>Local demo password<input type="password" name="password" required/></label><button className="primary">Open workspace <ArrowRight size={16}/></button><small>Fictional cases only. Do not use patient records.</small></form>{notice}</div>
 const admin=s.role==='Admin',review=admin||s.role==='Reviewer',cases:any[]=s.cases||[],c=cases.find(x=>x.id===id),support=s.role==='Support'
 const filtered=cases.filter(x=>(group==='All cohorts'||x.cohort===group)&&(view!=='Queries'||x.query)&&(status==='All statuses'||x.status===status)&&(x.ref+' '+x.package+' '+x.owner).toLowerCase().includes(q.toLowerCase())).sort((a,b)=>sort==='Amount'?b.paise-a.paise:sort==='Recent'?b.updated.localeCompare(a.updated):a.ref.localeCompare(b.ref))
 const overview=view==='Overview',size=overview?6:10
 const walkthrough=cases.find(x=>x.ref==='RB-1042')
 const controls=<div className="row">{!support&&<><a className="btn" href="/api/samples"><Download size={15}/> Sample files</a><button className="primary" onClick={()=>go('New claim')}><Plus size={16}/>New claim</button></>}</div>
 return <div className="flex shell">
 <aside><div className="px-3">{brand}</div><div className="extra px-3 mt-8 mb-2 cap text-slate-400">Workspace</div>
 {Object.entries(nav).map(([v,Icon]:any)=>support&&v!=='Support'?null:<button key={v} className={(v===view||v==='Claims'&&['Review','New claim'].includes(view))?'active':''} onClick={()=>go(v)}><Icon size={18}/>{v}</button>)}
 <div className="extra mt-auto p-3"><small>Seven-day evaluation</small><div className="h-1.5 bg-slate-600 rounded my-3"><div className="h-full bg-teal-300 rounded" style={{width:Math.min(100,s.day*100/7)+'%'}}/></div> {s.day>7?'Pilot ended':'Day '+s.day+' of 7'}<small className="mt-4">Azeel Technologies</small></div>
 <button onClick={async()=>{await api('logout',{});S(null);C('')}}><LogOut size={16}/>Sign out</button></aside>
 <div className="flex-1 min-w-0"><header className="apart"><div className="row"><Building2 size={18}/><b>{s.hospital} workspace</b><span className="tag teal">Synthetic sandbox</span></div><div className="row"><small>Day {s.day} / 7</small><b>{support?'Pratyush · Support':s.role}</b></div></header>
 <main className="flow"><div className="apart"><div><h1>{overview?'Claims overview':view==='Review'?c?.ref:view==='Pilot'?'Pilot settings':view==='Reports'?'Evaluation report':view}</h1><small>{overview?'Billing desk · Document review':view==='Review'?c?.stage+' · '+c?.package+' · '+c?.cohort+' · '+money(c?.paise):'Fictional data only · No live submissions'}</small></div>{overview||view==='Claims'?controls:view==='Review'?<button onClick={()=>go('Claims')}>Back to claims</button>:null}</div>
 {overview&&<><div className="apart"><small>Choose a scheme and claim stage to practise a document check.</small><button onClick={()=>go('Scheme checklists')}><ShieldCheck size={15}/>Explore checklists</button></div>
 <div className="stats">{['All statuses','Needs attention','In review','Ready'].map((v,i)=>{const Icon=[FileText,TriangleAlert,Clock3,CheckCircle2][i];return <button key={v} className="panel stat" onClick={()=>{go('Claims');F(v)}}><div className="apart"><span>{i?v:'Total claims'}</span><Icon size={18} color={['#536b83','#b97114','#4072bb','#00826c'][i]}/></div><strong>{cases.filter(x=>!i||x.status===v).length}</strong></button>})}</div>
 {walkthrough?<div className="hero apart"><div><h3>Review a sample claim</h3><div className="mt-1 text-sm">Open RB-1042 to check a date mismatch and missing procedure note.</div></div><button className="primary" onClick={()=>go('Review',walkthrough.id)}>Open example <ArrowRight size={16}/></button></div>:<div className="hero">Use Pilot to start a blank evaluation or load sample cases.</div>}
 </>}
 {['Overview','Claims','Queries'].includes(view)&&<section className="panel" style={{padding:0,overflow:'hidden'}}>
 <div className="apart p-4"><h2>{overview?'Claim queue':filtered.length+' cases'}</h2>{overview?<button className="bare" onClick={()=>go('Claims')}>View all claims <ChevronRight size={15}/></button>:<div className="row">{[['All statuses','Draft','Processing','Processing failed','Needs attention','In review','Ready'],['All cohorts',...cohorts],['Reference','Recent','Amount']].map((arr,i)=><select key={i} aria-label={arr[0]} style={{width:'auto'}} value={[status,group,sort][i]} onChange={e=>{[F,G,T][i](e.target.value);P(0)}}>{arr.map(x=><option key={x}>{x}</option>)}</select>)}<input style={{width:190}} placeholder="Search ID, package, owner" value={q} onChange={e=>{Q(e.target.value);P(0)}}/></div>}</div>
 <div className="overflow-auto"><table><thead><tr>{['Case ID','Package','Claim value','Status','Next action','Owner',view==='Queries'?'Due':'Cohort',''].map(v=><th key={v}>{v}</th>)}</tr></thead><tbody>{filtered.slice(page*size,page*size+size).map(x=><tr key={x.id} onClick={()=>go('Review',x.id)}><td><button className="bare">{x.ref}</button></td><td>{x.package} {x.spec&&<span className="tag">{x.region||'KL'}</span>}</td><td>{money(x.paise)}</td><td>{tag(x.status)}</td><td>{x.status==='Ready'?'Reviewed':x.status==='Draft'?'Run checks':x.status==='In review'?'Sign off':x.status==='Processing failed'?'Retry':x.status==='Processing'?'Processing':x.findings.length+' findings'}</td><td>{x.owner}</td><td>{view==='Queries'?x.due:x.cohort}</td><td><ChevronRight size={14}/></td></tr>)}</tbody></table></div>
 {!filtered.length&&<p className="p-6">No matching cases.</p>}
 {!overview&&<div className="apart p-4"><button disabled={!page} onClick={()=>P(page-1)}>Previous</button>Page {page+1}<button disabled={(page+1)*size>=filtered.length} onClick={()=>P(page+1)}>Next</button></div>}</section>}
 {overview&&<div className="two"><div className="panel flow"><h2>Open findings</h2>{Object.entries(cases.flatMap(x=>x.findings).reduce((z:any,f:any)=>({...z,[f.msg]:(z[f.msg]||0)+1}),{})).sort((a:any,b:any)=>b[1]-a[1]).slice(0,4).map(([m,n]:any)=><div key={m} className="apart">{m}<b>{n}</b></div>)}</div><div className="panel flow"><h2>Flagged claim value</h2><h1>{money(cases.filter(x=>x.status==='Needs attention').reduce((sum,x)=>sum+x.paise,0))}</h1><small>Exposure only. Each flagged case counts once. Funding delays are tracked separately.</small><button onClick={()=>go('Reports')}>See evaluation results</button></div></div>}
 {view==='New claim'&&<div className="two"><form className="panel flow" onSubmit={e=>act('create',{rows:[form(e)]})}>{field('ref','Fictional reference · uppercase letters, digits and hyphens')}<ScopePicker s={s}/>{field('amount','Claim amount in whole rupees','32000')}{field('stage','Stage','Final',['Final','Pre-auth'])}{field('cohort','Cohort','Practice',cohorts)}{field('service','Service date','2026-11-10')}<button className="primary">Create claim</button></form><div className="flow panel"><h2>Import claim metadata</h2><a className="btn" href="/api/samples">Download template and sample documents</a><input type="file" accept=".csv" onChange={async e=>C(await e.target.files?.[0]?.text()||'')}/><pre className="overflow-auto">{csv}</pre><button disabled={!csv} onClick={()=>{const [head,...lines]=csv.trim().split(/\r?\n/);if(head!=='ref,package,amount,stage,cohort,service')return M('Check CSV header');const rows=lines.map(l=>Object.fromEntries(head.split(',').map((k,i)=>[k,l.split(',')[i]||''])));act('create',{rows})}}>Import rows</button></div></div>}
 {view==='Review'&&c&&<Review key={id} {...{s,c,act,M,refresh,review,busy,B,go}}/>}
 {view==='Scheme checklists'&&<Schemes {...{s,act}}/>}
 {view==='Pilot'&&<Pilot {...{s,act,admin}}/>}
 {view==='Reports'&&<Report s={s}/>}
 {view==='Support'&&<><p>Technical inbox · Pratyush Pandey · No patient documents or case details</p>{!s.tickets.length&&<div className="panel">No tickets. Open a case to request technical assistance.</div>}{s.tickets.map((t:any)=><form key={t.id} className="panel flow" onSubmit={e=>act('respond',{ticket:t.id,...form(e)})}><h2>{t.category} · {t.id}</h2><small>{date(t.updated)}</small>{support?<>{field('status','Ticket status',t.status,['Acknowledged','Assigned to Pratyush','Resolved','Reopened'])}{field('response','Technical response',t.response)}<button>Update ticket</button></>:<p>{t.status} · {t.response}</p>}</form>)}</>}
 {view==='Audit'&&<div className="panel flow">{s.audit.map((x:any,i:number)=><div className="apart border-b pb-3" key={i}><span>{x.actor} · {x.event} {x.case}</span><small>{date(x.at)} IST</small></div>)}</div>}
 </main></div>{notice}</div>
}
function Review({s,c,act,M,refresh,review,busy,B,go}:any){
 const pages=c.docs.filter((d:any)=>d.active).flatMap((d:any)=>d.pages.map((p:any)=>({...p,doc:d.id})))
 const [pid,select]=useState(''),[zoom,Z]=useState(100),[rot,R]=useState(0),[draft,D]=useState(c.draft),[replace,X]=useState('')
 const p=pages.find((x:any)=>x.id===pid)||pages[0]
 const locked=c.locked!==undefined
 useEffect(()=>D(c.draft),[c.draft,c.runs.length])
 const choose=(v:string)=>{select(v);Z(100);R(0);document.getElementById('source')?.scrollIntoView({behavior:'smooth'})}
 async function upload(files:File[]){
 try{for(const [i,file] of files.entries()){
 B('Processing '+(i+1)+' / '+files.length)
 const f=new FormData();f.append('file',file);f.append('replace',i===0?replace:'')
 await api('upload/'+c.id,f);D('');X('')
 let x:any
 do{await new Promise(r=>setTimeout(r,650));x=(await api('state')).cases.find((v:any)=>v.id===c.id)}while(x?.status==='Processing')
 if(x?.status==='Processing failed')throw Error('Processing failed. Retry or upload a readable replacement.')
 }M('Documents processed')}catch(e:any){M(e.message)}finally{B('');await refresh()}}
 return <>
 {c.spec&&<div className="hero flow"><div className="apart"><div><b>{c.package} · {c.spec.name}</b><p>{c.source.version} · §{c.spec.section}</p></div><a className="btn" target="_blank" rel="noopener noreferrer" href={c.source.url}>Source documents</a>{c.source.correction&&<a className="btn" href={c.source.correction} target="_blank" rel="noreferrer">Correction 437</a>}</div>
 <p>{c.source.scope}</p><div className="apart"><span>Upload missing files before reviewing. Changing documents resets evidence confirmations.</span><a className="btn" href={'/api/packet/'+c.id}>Download practice packet</a></div></div>}
 {c.ref==='RB-1042'&&<div className="hero"><b>Guided example</b> · <a className="underline" href="/api/samples">Download and unzip sample files</a>. Replace the lab report with the corrected PDF, add the procedure note, then confirm the signature and review the result.</div>}
 <div className="panel apart">{tag(c.status)}<small>{c.spec?c.source.version:s.rule.version} · {c.owner} · {date(c.updated)}</small><div className="row">
 {['Manual','Assisted'].map(m=><button key={m} disabled={!!c.timer&&c.timer[0]!==m} onClick={()=>act('timer',{mode:m})}>{c.timer?.[0]===m?'Pause':'Start'} {m} · {Math.round(c.times[m]||0)}s</button>)}
 <button className="primary" disabled={!!busy} onClick={()=>act(c.status==='Processing failed'?'retry':'run')}>{c.status==='Processing failed'?'Retry':'Run checks'}</button></div></div>
 {c.cohort==='Held-out'&&!s.frozen&&<p className="hero">Ask the admin to freeze rules in Pilot before running the held-out evaluation.</p>}
 <div className="two" style={{alignItems:'start'}}>
 <div className="panel flow" id="source"><div className="apart"><h2>Source documents</h2><small>{pages.length} active pages</small></div>
 <div className="row">{pages.map((x:any,i:number)=><button key={x.id} className={x.id===p.id?'primary':''} onClick={()=>choose(x.id)}>{i+1} · {x.kind} / p{x.number}</button>)}</div>
 {p&&<><div className="apart"><small>{p.method} · {p.verified?'Extracted':'Review required'}</small><div className="row"><button onClick={()=>Z(Math.max(50,zoom-25))}>−</button>{zoom}%<button onClick={()=>Z(Math.min(250,zoom+25))}>+</button><button aria-label="Rotate" onClick={()=>R(rot+90)}><RotateCw size={15}/></button></div></div>
 <div className="viewer"><img alt="Document evidence" style={{width:zoom+'%',transform:'rotate('+rot+'deg)'}} src={'/api/page/'+c.id+'/'+p.id}/></div>
 <div className="panel flow"><h3>Document intelligence</h3><small>Local nearest-neighbour model · heading similarity, not approval probability</small>
 {Object.entries(p.signals||{}).map(([k,v]:any)=><div key={k} className="apart"><b>{k}</b><span className="tag blue">{Math.round(v.similarity*100)}% text match</span><small className="w-full">{v.line}</small></div>)}
 {!Object.keys(p.signals||{}).length&&<small>No reliable heading match. Review manually.</small>}
 {p.ambiguous?.length>0&&<span className="tag amber">Confirm {p.ambiguous.join(', ')}</span>}
 <details><summary>Field sources</summary>{Object.entries(p.evidence||{}).map(([k,v]:any)=><p key={k}>{k} · {v.join(' / ')}</p>)}</details>
 {p.lines?.length>0&&<details><summary>PaddleOCR recognition scores</summary>{p.lines.map((l:any,i:number)=><div className="apart" key={i}><small>{l.text}</small>{Math.round(100*l.score)}%</div>)}</details>}</div>
 <details><summary>Extracted text and original values</summary><pre className="whitespace-pre-wrap text-xs">{p.text}</pre></details>
 <form className="flow" key={p.id} onSubmit={e=>{const {kind,reason,...fields}=form(e);act('field',{kind,reason,fields,page:p.id});D('')}}>{field('kind','Document classification',p.kind,['Unknown',...s.kinds])}<div className="two">{keys.map(k=>field(k,k,p.fields[k]))}</div>{field('reason','Reason for correction or OCR confirmation')}<button>Verify fields and recheck</button></form></>}
 <hr/><label>Upload action<select value={replace} onChange={e=>X(e.target.value)}><option value="">Add documents</option>{c.docs.filter((d:any)=>d.active).map((d:any,i:number)=><option key={d.id} value={d.id}>Replace {i+1} · {d.pages[0].kind}</option>)}</select></label>
 <div className="border border-dashed rounded-xl p-4" onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();if(!busy)upload(Array.from(e.dataTransfer.files))}}><b>{busy||'Drop fictional documents or choose files'}</b><small>Typed English · PDF, PNG or JPEG · 10 MB each</small><input type="file" accept=".pdf,.png,.jpeg,.jpg" multiple disabled={!!busy} onChange={e=>{upload(Array.from(e.target.files||[]));e.target.value=''}}/></div>
 </div>
 <div className="flow"><div className="panel flow"><div className="apart"><h2>Readiness checks</h2><span className="tag">{c.findings.length} open</span></div>
  {c.spec?<div className="flow"><div className="apart"><b>Evidence review</b><span>{c.checklist?.filter((x:any)=>x.status==='Verified').length||0} / {c.spec[c.stage].length} verified</span></div>
 {c.checklist?.map((x:any)=><div className="border rounded-lg p-3 flow" key={x.kind}><div className="apart"><b>{x.kind}</b><span className={'tag '+(x.status==='Verified'?'teal':x.status==='Candidate'?'blue':'amber')}>{x.status}</span></div><small>{x.detail}</small>
 <div className="row">{x.candidates.map((pid:string)=><button key={pid} onClick={()=>choose(pid)}>View page {pages.findIndex((v:any)=>v.id===pid)+1}</button>)}</div>
 {x.status==='Verified'?<><small>{c.confirmed[x.kind].reason}</small>{review&&<button onClick={()=>act('unverify',{kind:x.kind})}>Reopen check</button>}</>:review&&p&&<form className="flow" key={x.kind+p.id+x.candidates.join()} onSubmit={e=>act('evidence',{kind:x.kind,...form(e)})}>
 <label>Evidence page<select name="page" defaultValue={x.candidates[0]||''}><option value="">Select a source</option>{pages.map((a:any,i:number)=><option value={a.id} key={a.id}>{i+1} · {a.kind}</option>)}</select></label>
 {field('reason','Review note · what did you verify?')}<button>Confirm {x.kind}</button></form>}
 </div>)}</div>:<small>Required documents · {s.rule.packages[c.package]?.[c.stage]?.join(', ')||'Checklist unavailable'}</small>}
 {c.findings.filter((f:any)=>!f.id.startsWith(c.package+'-')).map((f:any)=><div className="flow rounded-lg border p-4" key={f.id}><div className="apart"><span className={'tag '+(f.level==='Review'?'blue':'amber')}>{f.level}</span><small>{f.id}</small></div><b>{f.msg}</b><div className="row">{f.pages.map((pid:string,i:number)=><button key={pid} onClick={()=>choose(pid)}>View source {i+1}</button>)}{review&&['amount','mismatch-Admission','mismatch-Discharge'].includes(f.id)&&<button onClick={()=>{const reason=prompt('Record verified evidence for treating this as a false alert');if(reason)act('dismiss',{issue:f.id,reason})}}>Dismiss with evidence</button>}{f.id==='signature'&&<button onClick={()=>act('verify')}>I checked the signature</button>}</div></div>)}
 {!c.findings.length&&<p>{c.status==='Draft'?'Run checks to begin.':c.status==='In review'?'Checks completed. Hospital sign-off required.':c.status}</p>}
 {!locked&&c.runs.length>0&&<button onClick={()=>act('lock')}>Lock predictions for scoring</button>}
 {review&&locked&&!c.truth&&<form className="flow" onSubmit={e=>act('score',form(e))}>{field('labels','Independent issue IDs, comma-separated. Blank = clean.')}<button>Save independent labels</button><button type="button" onClick={()=>act('score',{reveal:true})}>Reveal and score fictional reference</button></form>}
 {c.truth&&<small>Reference · {c.truth.join(', ')||'Clean'}</small>}
 {c.dismissed?.map((x:any)=><small key={x.issue}>Dismissed · {x.issue} · {x.reason}</small>)}
 {review&&c.status==='In review'&&<button className="primary" onClick={()=>act('sign')}>Sign off readiness</button>}
 {review&&c.status==='Ready'&&!c.corrected&&<button onClick={()=>act('corrected')}>Confirm pre-submission correction</button>}
 <a className="btn" href={'/api/report?id='+c.id}>Export saved readiness report</a></div>
 <form className="panel flow" onSubmit={e=>act('notes',form(e))}><h2>Assignment and query</h2>{field('owner','Assigned to',c.owner,['Billing','Reviewer','Clinical reviewer'])}{field('notes','Independent review / feedback',c.notes)}
 {field('query','Fictional payer query',c.query)}<label>Verified deadline (IST)<input name="due" type="datetime-local" defaultValue={c.due}/></label>
 <button type="button" onClick={()=>D('DRAFT • '+c.stage+' • '+c.ref+' / '+c.package+'\nSupporting pages for review:\n'+pages.map((p:any)=>p.kind+' p'+p.number+' — '+(p.fields['Case ID']||'[verify reference]')).join('\n')+'\nOutstanding checks: '+(c.findings.map((f:any)=>f.msg).join('; ')||'See review status')+'\nHospital reviewer to confirm before use.')}>Prepare {c.stage} draft</button>
 <button type="button" onClick={()=>D('Dear claims team,\nRegarding '+c.ref+', please review the following clarification for '+(c.query||'[enter query]')+': [hospital response].\nAvailable for verification: '+pages.map((x:any)=>x.kind).join(', ')+'.\nPlease confirm whether further information is needed.')}>Prepare query reply</button>
 <label>Draft only · no sending<textarea value={draft} name="draft" onChange={e=>D(e.target.value)}/></label><button>Save task and draft</button></form>
 <form className="panel flow" onSubmit={e=>act('help',form(e))}><h2>Request technical help</h2>{field('category','No patient data sent','OCR failure',['OCR failure','Rule clarification','Technical issue'])}<button>Send internal ticket to Pratyush</button></form>
 <div className="panel flow"><h2>Outcome history</h2>{c.events.map((x:any,i:number)=><p key={i}>{x.outcome} · {x.reason}<small>{date(x.at)}</small></p>)}
 {review&&<form className="flow" onSubmit={e=>act('outcome',form(e))}>{field('outcome','Outcome','Query',['Query','Resolved query','Rejection','Deduction','Approved, unpaid','Paid','Pending decision','Unknown'])}{field('reason','Verified reason','Unknown',['Missing documents','Inconsistent fields','Missed deadline','Eligibility','Package','Clinical','Technical failure','Funding delay','Unknown'])}{field('source','Source')}{['approved','deducted','paid'].map(k=>field(k,k+' (₹)'))}<button>Add historical outcome</button></form>}</div>
 <details className="panel"><summary>Validation history · {c.runs.length} runs</summary>{c.runs.map((x:any,i:number)=><p key={i}>{date(x.at)} · {x.version} · {x.issues.length} findings</p>)}</details>
 {s.role==='Admin'&&<button onClick={()=>confirm('Delete this case and stored documents?')&&act('delete')}>Delete case</button>}
 </div></div></>
}
function Pilot({s,act,admin}:any){return <div className="two"><div className="panel flow"><h2>Day {s.day} · {s.cases.length} of {s.limit} cases</h2>{['Agree scope and baseline','Measure manual practice reviews','Check findings against staff review','Freeze the evaluation rules','Run unseen packets and lock predictions','Score results and compare timing','Export report and record decision'].map((t,i)=><form key={i} onSubmit={e=>act('day',{day:i+1,...form(e)})}><b>{i+1}. {t}</b><textarea name="note" placeholder="Owner, feedback and decision" defaultValue={s.days[i+1]}/>{admin&&<button>Save day {i+1}</button>}</form>)}</div>
 <div className="flow"><div className="panel flow"><h2>PM-JAY simulation</h2><small>{s.rule.source} · {s.rule.version}</small>{Object.entries(s.rule.packages).map(([k,v]:any)=><p key={k}>{k} · Final: {v.Final.join(', ')}<small>Pre-auth: {v['Pre-auth'].join(', ')}</small></p>)}
 {admin&&!s.frozen&&<><form className="flow" onSubmit={e=>act('rules',form(e))}>{field('package','Package','DEMO-A',['DEMO-A','DEMO-B'])}{field('kind','Add or remove requirement',kinds[0],kinds)}<button>Toggle final requirement</button></form><button className="primary" onClick={()=>act('freeze')}>Freeze rules for evaluation</button></>}{s.frozen&&<b>Rules frozen</b>}</div>
 {admin&&<><form className="panel flow" onSubmit={e=>act('setup',form(e))}>{['team','reviewer','goal','limit'].map(k=>field(k,k,s[k]))}<button>Save settings</button></form><div className="panel flow"><h2>Sandbox controls</h2>{!s.start&&<button onClick={()=>act('start')}>Start seven-day pilot</button>}<button onClick={()=>act('clock',{offset:s.clock+1})}>Advance simulated day</button><button onClick={()=>act('clock',{offset:0})}>Restore real date</button>{['reset','empty'].map(a=><button key={a} onClick={()=>confirm('Erase all sandbox data for this hospital?')&&act(a)}>{a==='reset'?'Reset and load 30 cases':'Clear workspace'}</button>)}</div></>}</div></div>}
function Report({s}:any){
 const [g,G]=useState('Practice')
 const m=s.metrics[g]
 return <><div className="panel apart"><div className="row">{cohorts.map(v=><button className={v===g?'primary':''} key={v} onClick={()=>G(v)}>{v}</button>)}</div><div className="row">{['pdf','csv'].map(f=><a className="btn" key={f} href={'/api/report?group='+g+'&fmt='+f}>Export {f.toUpperCase()}</a>)}</div></div>
 <div className="stats">{Object.entries(m).map(([k,v]:any)=><div className="panel stat" key={k}><small className="capitalize">{k.replace(/[A-Z]/g,(a:string)=>' '+a.toLowerCase())}</small><strong>{v==null?'—':v+(['timeSavedPct','precision','recall'].includes(k)?'%':'')}</strong></div>)}</div><div className="panel flow"><h2>How to read these results</h2><p>Precision · {m.correct} correct alerts / {m.correct+m.falseAlerts} adjudicated alerts. Recall · {m.correct} correct alerts / {m.correct+m.missed} reference issues.</p><p>Lock predictions and score against independent labels to populate results. Timing uses median active minutes for paused sessions. A dash means insufficient data.</p><small>Selected fictional samples cannot establish rejection rates, payer approval or financial savings.</small></div></>
}
function ScopePicker({s}:any){
 const [region,set]=useState('IN')
 return <><label>Checklist jurisdiction<select name="region" value={region} onChange={e=>set(e.target.value)}>{['IN','AS','BR','KL','UP'].map(k=><option key={k} value={k}>{s.profiles[k].name}</option>)}</select></label>{field('package','Package','DEMO-A',['DEMO-A','DEMO-B','Other',...Object.keys(s.regional[region])])}</>
}
function Rules({s,act}:any){
 const [stage,setStage]=useState('Final'),[region,set]=useState('IN'),[q,Q]=useState(''),[catalogue,C]=useState<any[]>([]),[all,A]=useState(false),[limit,L]=useState(20)
 const src=s.profiles[region],packs=s.regional[region]
 useEffect(()=>{let active=true;C([]);if(['IN','BR','UP'].includes(region))api('catalogue/'+region).then(v=>{if(active)C(v)});return()=>{active=false}},[region])
 const rows=(all?catalogue:Object.keys(packs).map(code=>({code,name:packs[code].name}))).filter(x=>[x.code,x.name,...(x.specialties||[]),...(x.packages||[])].join(' ').toLowerCase().includes(q.trim().toLowerCase()))
 return <><div className="row">{['IN','AS','BR','KL','UP'].map(k=><button key={k} className={region===k?'primary':''} onClick={()=>{set(k);Q('');A(false);L(20)}}>{s.profiles[k].name}</button>)}</div>
 <div className="hero flow"><div className="apart"><b>{src.version}</b><div className="row"><a className="btn" target="_blank" rel="noreferrer" href={src.url}>Guidelines</a><a className="btn" target="_blank" rel="noreferrer" href={src.master}>{region==='AS'?'Hospital registry':'Source'}</a></div></div>{src.scope}</div>
 <div className="panel flow"><div className="apart"><div className="row"><button className={!all?'primary':''} onClick={()=>A(false)}>Checklists · {Object.keys(packs).length}</button>{['IN','BR','UP'].includes(region)&&<button className={all?'primary':''} onClick={()=>A(true)}>Code index · {catalogue.length}</button>}</div><div className="row">{['Pre-auth','Final'].map(k=><button className={stage===k?'primary':''} key={k} onClick={()=>setStage(k)}>{k==='Final'?'Claim submission':'Pre-authorisation'}</button>)}</div></div>
 <input placeholder="Search by procedure or code" value={q} onChange={e=>{Q(e.target.value);L(20)}}/><small>{rows.length} matches · Only mapped checklists allow rehearsal. Each starts with one missing document.</small></div>
 <div className="two">{rows.slice(0,limit).map((x:any)=>{const k=x.code,v=packs[k];return <div key={k} className="panel flow"><div className="apart"><span className="tag teal">{k}</span><small>{v?v[stage].length+' checks':'Manual review required'}</small></div><h2>{x.name}</h2>{x.refs&&<small>{x.specialties.join(', ')} · {region==='BR'?'Tier 2 rows':'UP PDF pages'} {x.refs.join(', ')}</small>}{region==='BR'&&x.refs&&<small>Workbook references · {x[stage].join(', ')||'No mapped IDs'}</small>}{v&&<><div className="row">{v[stage].map((item:string)=><span className="tag" key={item}>{item}</span>)}</div><button className="primary mt-auto" onClick={()=>act('walk',{package:k,stage,region})}>Start {k} rehearsal <ArrowRight size={16}/></button></>}</div>})}</div>{rows.length>limit&&<button onClick={()=>L(limit+20)}>Show more</button>}</>
}

function Schemes({s,act}:any){
 const [scheme,set]=useState('AB-PMJAY')
 const aaa=scheme==='AAA'
 return <>
 <div className="panel flow">
 <h2>Choose a scheme</h2>
 <div className="row">{['AB-PMJAY','AA-MMJAY','AAA'].map(k=><button key={k} aria-pressed={scheme===k} className={scheme===k?'primary':''} onClick={()=>set(k)}>{k}</button>)}</div>
 {scheme==='AB-PMJAY'?<small>Choose a region, then select pre-authorisation or claim submission. Only selected packages have practice checklists.</small>:<small>Assam · Confirm current scheme requirements with the claims desk.</small>}
 </div>
 {scheme==='AB-PMJAY'?<Rules {...{s,act}}/>:<section className="panel flow" key={scheme}>
 <div className="apart"><h2>{aaa?'Atal Amrit Abhiyan':'Ayushman Asom · Mukhya Mantri Jan Arogya Yojana'}</h2><span className="tag amber">Manual review only</span></div>
 <p>Verify facility participation, the current package and the documents required at each stage. PRAI cannot assess readiness for this scheme.</p>
 <div className="row"><a className="btn" target="_blank" rel="noreferrer" href={'https://atalamritabhiyan.assam.gov.in/information-services/detail/'+(aaa?'aaa':'pmjaymmjay')+'-hospitals'}>Assam hospital registry</a></div>
 </section>}
 </>
}
