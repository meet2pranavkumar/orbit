import {siteFiles,readSaved,readProfile} from './session'
import {useEffect,useState} from 'react'
import {CalendarDays,Orbit,Bookmark,Search,MapPin,BriefcaseBusiness,GraduationCap,Newspaper,SlidersHorizontal,RefreshCw,Clock3,Check,Route,UserRound,ChartNoAxesColumn,UsersRound} from 'lucide-react'
import {windowMatch,type Data,type Row,type Profile,blank,date,match,results,roleStatus,aiCert,freeCert,courseFilter,courseFilters,courseHash,courseProviders} from './model'
import {Roadmap,type Target} from './roadmap'
import {Signals,External,Logo,Save} from './ui'
import {Certificate,Program,OpportunityDetails} from './opportunities'
import {Fit,Skills} from './profile'

const site=siteFiles(document.baseURI)
const tabs=['Internships','Free courses','Tech news','Student ambassadors','Events & programs'],icons=[BriefcaseBusiness,GraduationCap,Newspaper,UsersRound,CalendarDays]
const sections=['','#courses','#news','#ambassadors','#events']
function linkTo(n:number,filter='All'){
 const hash=n===1?courseHash(filter):sections[n]
 window.history.replaceState(null,'',location.pathname+location.search+hash)
}
const filters=[['All','India','Remote','B.Tech named'],courseFilters,[],['All','Open','Upcoming','Check dates','Closed'],['All','Workshop','Webinar','Hackathon','Competition','Student program']]
const firstTarget={company:'Amazon',url:'',skill:''}
const top=()=>window.scrollTo({top:0})
export default function Page(){
 const [data,set]=useState<Data>(),[err,error]=useState(false),[tab,T]=useState(0)
 const [period,setPeriod]=useState('Any time')
 const [query,Q]=useState(''),[filter,F]=useState('All'),[org,O]=useState(''),[sort,S]=useState('Featured')
 const [more,M]=useState(12),[saved,B]=useState<Row[]>([]),[only,A]=useState(false),[shown,H]=useState(false)
 const [profile,P]=useState<Profile>(blank),[target,select]=useState<Target|null>(null)
 const [edit,E]=useState(false),[job,J]=useState<Row|null>(null)
 const [indiaOnly,setIndia]=useState(false),[detail,show]=useState<Row|null>(null)
 useEffect(()=>{
   function follow(){
     const activeFilter=courseFilter(location.hash)
     const n=activeFilter!=='All'?1:sections.indexOf(location.hash)
     if(n<0)return
     setPeriod('Any time');select(null);A(false);T(n);show(null);E(false);J(null);setIndia(false)
     F(activeFilter);Q('');O('');M(12);S('Featured')
   }
   follow();window.addEventListener('hashchange',follow)
   return()=>window.removeEventListener('hashchange',follow)
 },[])
 useEffect(()=>{
   try{B(readSaved(JSON.parse(localStorage.getItem(site.key('saved'))||'[]')))}catch{}
   try{P(readProfile(JSON.parse(localStorage.getItem(site.key('profile'))||'null')))}catch{}
   const controller=new AbortController()
   async function load(){
     try{
       const response=await fetch(site.feed,{cache:'no-store',signal:controller.signal})
       if(!response.ok)throw Error('Could not load feed')
       const feed:Data=await response.json()
       if(feed?.version!==3||!feed.paths||!Array.isArray(feed.items)||!feed.items.length||
          !Array.isArray(feed.failed)||!Array.isArray(feed.ok)||!Array.isArray(feed.companies))throw Error('Invalid snapshot')
       feed.items=feed.items.filter(r=>r.k!==0||((r.btech==='explicit'||r.btech==='related')&&r.eligibility))
       set(feed);error(false)
     }catch{if(!controller.signal.aborted)error(true)}
   }
   load()
   const id=setInterval(load,3600000)
   return()=>{clearInterval(id);controller.abort()}
 },[])
 function store(key:string,v:unknown){try{localStorage.setItem(site.key(key),JSON.stringify(v))}catch{alert('Browser storage unavailable. Changes only last for this session.')}}
 function update(v:Profile){P(v);store('profile',v)}
 function mark(i:Row){
   const b=saved.some(j=>j.u===i.u)?saved.filter(j=>j.u!==i.u):[i,...saved]
   B(b);store('saved',b)
 }
 function reset(n=tab){setPeriod('Any time');Q('');F('All');O('');M(12);S('Featured');setIndia(false);show(null);linkTo(n)}
 function explore(save=false){const n=save?saved[0]?.k||0:0;J(null);select(null);A(save);T(n);reset(save?0:n);top()}
 function plan(company='Amazon',url='',skill=''){linkTo(0);J(null);select({company,url,skill});top()}
 if(!data)return <main className="empty">{err?<>Couldn’t load the latest opportunities. <button className="link" onClick={()=>window.location.reload()}>Try again</button></>:'Loading Orbit…'}</main>
 const stale=data.date < new Date(Date.now()+19800000-86400000).toISOString().slice(0,10)
 const active=new Map(data.items.map(r=>[r.u,r]))
 const base=(only?saved.map(r=>active.get(r.u)||r):data.items).map(r=>r.k===3?{...r,tag:active.has(r.u)?roleStatus(r):'Check dates'}:r)
 const focusRow=detail&&(base.find(r=>r.u===detail.u)||detail)
 const group=base.filter(i=>i.k===tab),marks={saved,mark}
 const rows=results(group.filter(i=>windowMatch(i,period)),query,org,filter,sort,profile,tab===3&&indiaOnly)
 const certs=tab===1?group.filter(freeCert):[]
 const providers=tab===1?courseProviders(group,filter):new Map([...new Set(group.map(i=>i.x))].sort().map(x=>[x,0]))
 function changeFilter(next:string){
   if(tab===1&&org&&!courseProviders(group,next).has(org))O('')
   F(next);M(12);if(!only)linkTo(tab,next)
 }
 const skillNames=Object.keys(data.paths).sort()
 const employers=new Set(data.items.filter(i=>i.k===0).map(i=>i.x))
 return <><header><nav>
  <button className="brand" onClick={()=>explore()}><Orbit size={32}/>Orbit</button>
  <button className={!only&&!target?'active':''} onClick={()=>explore()}>Explore</button>
  <button className={target?'active':''} onClick={()=>plan(target?.company||firstTarget.company)}><Route size={18}/>Company skills</button>
  <button className={only&&!target?'active':''} onClick={()=>explore(true)}><Bookmark size={17}/>Saved {saved.length||''}</button>
  <button className="status" aria-label="Show data sources" aria-expanded={shown} onClick={()=>H(!shown)}><RefreshCw size={14}/>Last updated {date(data.date)}</button>
  <button className="profile-btn" onClick={()=>E(true)}><UserRound size={17}/>My skills {profile.skills.length||''}</button>
 </nav></header>
 <main>
 {(shown||err||data.failed.length>0||stale)&&<aside>
   {err&&'Couldn’t reload the feed. Showing the last available results. '}{stale&&<>Last refreshed on {date(data.date)}. Check the provider’s page for current availability. </>}{data.failed.length>0&&'Unavailable or cached: '+data.failed.join(', ')+'. '}
   {shown&&<div>Checked {date(data.date)} · {employers.size} companies with listings out of {data.companies.length} monitored. Successful sources: {data.ok.join(', ')}. Daily refresh scheduled for 8 AM IST. Some courses are hand-picked and require manual review.</div>}
 </aside>}
 {target?<Roadmap data={data} marks={marks} target={target} select={select} fit={J} profile={profile} update={update}/>:<>
 <section className="hero"><div className="sky"/><h1>{only?'Saved for later':tab===3?'Student ambassadors':tab===1?'Free courses':tab===0?'B.Tech internships':'Explore tech opportunities'}</h1>
 <p>{only?'Bookmarks are stored in this browser.':tab===0?'Engineering and technology internships for current bachelor’s students. Check branch, graduation year and location before applying.':tab===3?'Compare roles, eligibility and deadlines for your campus.':tab===1?'Find free courses and see how to earn a certificate.':'Internships, campus roles, courses and tech news in one place.'}</p>
 <label className="search"><Search size={21}/><input value={query} onChange={e=>{Q(e.target.value);M(12)}} placeholder={['Search roles, companies, skills or locations','Search courses, topics or providers','Search headlines or publishers','Search companies, eligibility or duties','Search workshops, competitions and programs'][tab]}/>{query&&<button onClick={()=>Q('')}>Clear</button>}</label></section>
 <div className="tabs">{[0,3,1,4,2].map(n=>{const s=only&&n===0?'Saved roles':tabs[n],Icon=icons[n];return <button key={s} aria-pressed={tab===n} className={tab===n?'active':''} onClick={()=>{T(n);reset(only?0:n)}}><Icon size={19}/>{s}<small>{base.filter(i=>i.k===n).length}</small></button>})}</div>
 <div className="tools discovery" aria-label="Discovery dates">
 {['Any time','Added Today','Added This Week','Closing Soon'].map(s=><button key={s} className={period===s?'pill':''} aria-pressed={period===s} onClick={()=>{setPeriod(s);M(12)}}>{s}{s!=='Any time'&&' · '+group.filter(r=>windowMatch(r,s)).length}</button>)}
 <span className="caption">{data.items.filter(i=>i.k!==2&&windowMatch(i,'Added Today')).length} new opportunities today across Orbit{data.updated&&' · Last updated '+new Date(data.updated).toLocaleString('en-IN',{timeZone:'Asia/Kolkata',day:'numeric',month:'short',hour:'numeric',minute:'2-digit'})+' IST'}</span>
 </div>
 <div className="tools">{filters[tab].map(s=><button key={s} aria-pressed={filter===s} className={filter===s?'pill':''} onClick={()=>changeFilter(s)}>{s}{s==='AI certificates'?' · '+certs.filter(aiCert).length:s==='Free certificate'?' · '+certs.length:''}</button>)}
 {tab===3&&<button className={'india-toggle '+(indiaOnly?'pill':'')} aria-pressed={indiaOnly} onClick={()=>{setIndia(!indiaOnly);M(12)}}>{indiaOnly?<Check size={15}/>:<MapPin size={15}/>}India eligible</button>}
 <select aria-label={tab===1?'Course provider':'Source'} value={org} onChange={e=>{O(e.target.value);M(12)}}><option value="">All {['companies','providers','publishers','companies','organizers'][tab]}</option>{Array.from(providers,([s,n])=><option key={s} value={s}>{s}{n?' ('+n+')':''}</option>)}</select>
 <div className="sort"><SlidersHorizontal size={15}/><select aria-label="Sort" value={sort} onChange={e=>{S(e.target.value);M(12);if(e.target.value==='Best match'&&!profile.skills.length)E(true)}}><option value="Featured">{tab===2?'Latest':tab===3?'Open first':'Featured'}</option>
 {tab===0&&<option>Best match</option>}{tab===3?<option>Latest announced</option>:tab!==2&&<option>Newest first</option>}<option>A–Z</option></select></div></div>
 {tab===1&&<aside><strong>{certs.length} free certificates from {new Set(certs.map(c=>c.x)).size} providers.</strong> Select “How to earn it” for course requirements and exam details.</aside>}
 {tab===3&&<aside>{group.filter(i=>i.tag==='Open').length} open programs, including campus leads and partners. “India eligible” includes worldwide programs. “Check dates” means the current intake is unconfirmed.</aside>}
 {tab===0&&sort==='Best match'&&<aside>{profile.skills.length?'Sorted by skill coverage. Roles marked ineligible appear last.':'Add your skills to sort by match.'} <button className="link" onClick={()=>E(true)}>Edit skills</button></aside>}
 {(period!=='Any time'||query||filter!=='All'||org||indiaOnly)&&<div className="result-count" aria-live="polite">{rows.length} {rows.length===1?'result':'results'} <button className="link" onClick={()=>reset(only?0:tab)}>Reset filters</button></div>}
 <div className="grid">{rows.slice(0,more).map(i=>{
   if(tab===3)return <Program key={i.u} row={i} marks={marks} show={show}/>
   if(tab===1&&i.tag==='Free certificate'&&i.certificate)return <Certificate key={i.u} row={i} marks={marks} show={show}/>
   const current=active.has(i.u)
   const score=match(i,profile.skills).percent
   return <article key={i.u}><div className="top">
    {tab===0&&current?<button className="company-link" title={'Explore '+i.x+' skills'} onClick={()=>plan(i.x)}><Logo name={i.x}/>{i.x}</button>:<><Logo name={i.x}/>{i.x}</>}
    <Save item={i} marks={marks}/></div>
    {tab===0&&i.btech&&<div className="badges signals"><span>{i.btech==='explicit'?'B.Tech named':'Related bachelor’s degree'}</span></div>}
    <Signals row={i}/>
    <h2><External item={i}>{i.t}</External></h2>
    {tab!==2&&<div className="loc">{tab===0?<MapPin size={16}/>:<GraduationCap size={16}/>}<span title={i.l}>{i.l}</span></div>}
    {!current&&<div className="caption">No longer in the current feed</div>}
    {tab===0&&<>
     <div className="badges">{i.skills?.slice(0,3).map(s=><span key={s}>{s}</span>)}{(i.skills?.length||0)>3&&<span>+{i.skills!.length-3}</span>}</div>
     <div className="match-actions">
      <button className="light" onClick={()=>J(i)}><ChartNoAxesColumn size={17}/>{profile.checks[i.u]==='blocked'?'Check eligibility':score===null?'Check match':score+'% skill match'}</button>
      {current&&<button className="link" onClick={()=>plan(i.x,i.u)}><Route size={16}/>Roadmap</button>}
     </div></>}
    <footer>{tab===1?<b><Check size={14}/>{i.tag}</b>:<><Clock3 size={13}/>{i.tag} {i.d&&date(i.d)}</>}<External item={i}>{['View role',i.tag==='Free resource'?'Open resource':'View course','Read article','','View program'][tab]}</External></footer>
   </article>})}</div>
 {!rows.length&&<div className="empty">{only&&!group.length?'No bookmarks here yet. Use the bookmark icon to save an item.':'No matches. Try another search or filter.'}<button className="link" onClick={()=>{reset();A(false)}}>Explore all</button></div>}
 {more<rows.length&&<button className="load" onClick={()=>M(more+24)}>Show more · {rows.length-more} remaining</button>}
 <div className="empty caption">Check eligibility and availability at the source. {tab===0?'“B.Tech named” shows postings that mention B.Tech directly. Other matches list a relevant bachelor’s degree. Confirm degree equivalence with the employer.':tab===3?'Some roles are unpaid or have referral targets. Check the requirements before applying.':''}</div></>}
 </main>
 {focusRow&&<OpportunityDetails row={focusRow} marks={marks} close={()=>show(null)}/>}
 {edit?<Skills names={skillNames} profile={profile} update={update} close={()=>E(false)}/>:job&&<Fit row={job} profile={profile} update={update} close={()=>J(null)} edit={()=>E(true)} learn={s=>plan(job.x,active.has(job.u)?job.u:'',s)}/>}</>
}
