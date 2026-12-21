import {useState} from 'react'
import {BookOpen,Check,CheckCircle2,ChevronDown,Circle,Route,Search} from 'lucide-react'
import {date,freeCert,rank,toggle,type Row,type Data,type Path} from './model'
import {Logo,External,Save,type Marks} from './ui'
import type {Personal} from './profile'
export type Target={company:string,url:string,skill:string}
type Props=Personal&{data:Data,marks:Marks,target:Target,select:(target:Target)=>void,fit:(r:Row)=>void}
function Plan({skill,path,data,company,role,profile,update,marks}:Personal&{skill:string,path:Path,data:Data,company:string,role?:Row,marks:Marks}){
 const [start,apply]=[path.start,path.apply].map(key=>data.items.find(i=>i.id===key))
 // Prefer the roadmap's own awards, then exact skill names in course titles.
 const titleMatch=new RegExp('(?:^|[^a-z0-9+#])'+skill.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+'(?![a-z0-9+#])','i')
 const awards=new Map<string,Row>()
 for(const course of [start,apply,...data.items]){
   if(course&&freeCert(course)&&!course.pending&&
      (course===start||course===apply||(skill.length>1&&titleMatch.test(course.t)))){
     awards.set(course.u,course)
     if(awards.size===3)break
   }
 }
 const goal=role?role.t:'a '+company+' internship'
 const steps=[
   {title:'Learn the fundamentals',text:'Start with the introductory lessons. Explain three key concepts in your own words.',course:start},
   {title:'Practise with examples',text:path.start===path.apply?'Rebuild a course example from memory and change one constraint.':'Complete one hands-on exercise. Save your result and describe how you checked it.',course:path.start!==path.apply?apply:undefined},
   {title:'Build a portfolio example',text:path.task,course:undefined},
   {title:'Prepare for the interview',text:'Connect your example to '+goal+'. Explain your decisions, a trade-off and the result in two minutes.',course:data.items.find(i=>i.id==='hp362')}
 ]
 const ids=steps.map((_,index)=>skill+'-'+index+(index===3?'-'+(role?.u||company):''))
 const done=ids.filter(id=>profile.done.includes(id)).length
 return <div className="panel plan">
   <div className="eyebrow"><Route size={16}/>Learning roadmap</div>
   <div className="between"><h2>{skill}</h2><span className="caption">{done} of 4 done</span></div>
   <progress max={4} value={done} aria-label="Roadmap completion"/>
   <ol>{steps.map((s,n)=>{
     const id=ids[n],checked=profile.done.includes(id),course=s.course
     return <li key={id}>
       <button className="step-check" aria-pressed={checked} aria-label={'Mark '+s.title+' complete'} onClick={()=>update({...profile,done:toggle(profile.done,id)})}>{checked?<CheckCircle2/>:<Circle/>}</button>
       <div><strong>{s.title}</strong><p>{s.text}</p>
       {course&&<div className="resource"><Logo name={course.x}/><div><External item={course}>{course.t}</External><div className="caption">{course.x} · {course.tag}</div></div><Save item={course} marks={marks}/></div>}
       {!course&&(n===0||n===1&&path.start!==path.apply)&&<p>Resource unavailable in the latest feed.</p>}
       </div></li>
   })}</ol>
   <h3>Free certificates for {skill}</h3>
   {awards.size===0&&<p className="caption">No matching free certificate in the current catalogue.</p>}
   {Array.from(awards.values(),course=>
     <div className="resource" key={course.u}>
       <Logo name={course.x}/>
       <div><External item={course}>{course.t}</External>
         <div className="caption">{course.x} · {course.certificate||course.l||course.tag}</div>
         {course.info&&course.info!==course.u&&<a href={course.info} target="_blank" rel="noopener noreferrer">Certificate details</a>}
       </div>
       <Save item={course} marks={marks}/>
     </div>)}
   <button className="light" onClick={()=>update({...profile,skills:toggle(profile.skills,skill)})}>{profile.skills.includes(skill)?<><Check size={17}/>In my skills · Remove</>:<>Add {skill} to my skills</>}</button>
   <p className="caption">Progress is saved in this browser. Study and practice carry over across companies.</p>
 </div>
}

export function Roadmap({data,profile,update,marks,target,select,fit}:Props){
 const [expanded,expand]=useState(false),[search,find]=useState('')
 const courses=new Set(data.items.filter(i=>i.k===1&&!i.pending).map(i=>i.id))
 const available=(s:string)=>{
   const path=data.paths[s]
   return path&&courses.has(path.start)&&courses.has(path.apply)
 }
 const jobs=data.items.filter(i=>i.k===0&&!i.pending&&i.tag!=='Closed'&&i.skills?.some(available))
 const employers=[...new Set(jobs.map(i=>i.x))].sort()
 if(!employers.length)return <div className="panel empty">No current internships with a complete learning roadmap.</div>
 const company=employers.includes(target.company)?target.company:employers[0]
 const {url,skill}=target
 const all=jobs.filter(i=>i.x===company).sort((a,b)=>a.t.localeCompare(b.t))
 const role=all.find(i=>i.u===url)
 const scope=role?[role]:all
 const counts=rank(scope).filter(([s])=>available(s))
 const active=counts.find(([s])=>s===skill)?.[0]||counts[0]?.[0]
 const visible=counts.filter(([s])=>s.toLowerCase().includes(search.trim().toLowerCase()))
 if(!expanded&&visible.findIndex(([s])=>s===active)>=7)visible.unshift(...visible.splice(visible.findIndex(([s])=>s===active),1))
 const evidence=scope.filter(r=>r.skills?.includes(active))
 function change(company:string,url=''){find('');expand(false);select({company,url,skill:''})}
 return <>
   <section className="company-head">
    <div className="eyebrow"><Route size={17}/>Company skills</div>
    <h1>What companies look for</h1><p>Explore {employers.length} companies with current internships. Choose a skill to see its roadmap, courses and available free certificates.</p>
    {target.company!==company&&<p role="status">No current roadmap for {target.company}. Showing {company}.</p>}
    {target.company===company&&url&&!role&&<p role="status">This role has no current roadmap. Showing all matching roles at {company}.</p>}
    <div className="selectors">
      <label>Company<select value={company} onChange={e=>change(e.target.value)}>
        <optgroup label="With current listings">{employers.map(x=><option key={x} value={x}>{x} ({jobs.filter(i=>i.x===x).length})</option>)}</optgroup>
      </select></label>
      <label>Internship<select value={role?.u||''} onChange={e=>change(company,e.target.value)} disabled={!all.length}>
        <option value="">All roles ({all.length})</option>
        {all.map((r,n)=><option key={r.u} value={r.u}>{r.t} · {r.l} · #{n+1}</option>)}
      </select></label>
    </div>
   </section>
   {!active?<div className="panel empty">{!all.length?'No listings available for this company. Try another employer.':'No skills detected in this role. Review the original listing.'}{role&&<External item={role}>View role</External>}</div>:
   <div className="road-grid">
    <div className="panel demand">
     <div className="employer"><Logo name={company}/><div><h2>{company}</h2><div className="caption">{counts.length} skills · {scope.length} {scope.length===1?'listing':'listings'} · {date(data.date)}</div></div></div>
     {role&&<div className="role-label">{role.t}<button className="link" onClick={()=>change(company)}>All company roles</button></div>}
     <p>Choose a skill for its roadmap. Counts include required, optional and example skills, once per listing.</p>
     {counts.length>7&&<label className="search compact"><Search size={17}/><input value={search} placeholder="Filter skills" onChange={e=>find(e.target.value)}/></label>}
     <div className="ranks">{visible.slice(0,expanded?undefined:7).map(([s,n])=>
       <button key={s} aria-pressed={s===active} onClick={()=>{
         select({company,url:role?.u||"",skill:s})
         if(window.innerWidth<801)document.querySelector('.plan')?.scrollIntoView({behavior:'smooth'})
       }}>
         <span>{s}{profile.skills.includes(s)&&<Check size={15} aria-label="In my skills"/>}</span>
         <span>{n} / {scope.length}</span>
         {!role&&<i><i style={{width:(n/scope.length*100)+'%'}}/></i>}
       </button>)}
       {!visible.length&&<p>No skill matches that search.</p>}
     </div>
     {visible.length>7&&<button className="link" onClick={()=>expand(!expanded)}>{expanded?'Show fewer':'Show all '+visible.length+' skills'}<ChevronDown size={16}/></button>}
     <p className="caption">Based on text in the postings Orbit collected. Some mentions may be missed or refer to the wider team.</p>
    </div>
    <Plan key={active} skill={active} company={company} role={role} path={data.paths[active]} data={data} profile={profile} update={update} marks={marks}/>
    <div className="panel sources">
      <h3><BookOpen size={19}/>{evidence.length} {evidence.length===1?'posting mentions':'postings mention'} {active}</h3>
      <div className="evidence">{evidence.map(r=><div className="evidence-row" key={r.u}><div><External item={r}>{r.t}</External><p>{r.l} · {r.tag} {date(r.d)}</p></div><button className="light" onClick={()=>fit(r)}>Check match</button></div>)}</div>
    </div>
   </div>}
 </>
}
