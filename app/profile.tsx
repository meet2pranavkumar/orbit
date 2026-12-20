import {useState} from 'react'
import {ListChecks,Route,Search,SlidersHorizontal} from 'lucide-react'
import {match,toggle,type Profile,type Row,type Check} from './model'
import {Choice,External,Logo,Modal} from './ui'

export type Personal={profile:Profile,update:(v:Profile)=>void}
type Editor=Personal & {close:()=>void}
export function Skills({profile,update,close,names}:{names:string[]}&Editor){
 const [query,set]=useState('')
 const [draft,edit]=useState(profile.skills)
 const choices=names.filter(s=>s.toLowerCase().includes(query.toLowerCase().trim()))
 return <Modal title="My skills" close={close}>
   <p>Choose skills you can demonstrate in an interview. Orbit saves your choices in this browser.</p>
   <label className="search"><Search size={19}/><input placeholder="Find a skill" value={query} onChange={e=>set(e.target.value)}/></label>
   <div className="between"><strong>{draft.length} selected</strong><button className="link" onClick={()=>edit([])}>Clear selection</button></div>
   <div className="choices">
     {choices.map(s=><Choice key={s} name={s} on={draft.includes(s)} click={()=>edit(toggle(draft,s))}/>)}
     {!choices.length&&<p>No matching skill in the current list.</p>}
   </div>
   <div className="actions"><button className="solid" onClick={()=>{update({...profile,skills:draft});close()}}>Save skills</button></div>
 </Modal>
}
export function Fit({row,profile,update,close,edit,learn}:Editor&{row:Row,edit:()=>void,learn:(skill:string)=>void}){
 const m=match(row,profile.skills)
 const state=profile.checks[row.u]||'unknown'
 const response=state==='blocked'?'An eligibility issue may prevent you from applying. Confirm the requirements with the employer.':
   state==='unknown'?'Review the eligibility rules before you apply.':m.percent===null?'Review the listed skills.':
   m.gaps.length?'Prepare examples for the skill gaps below.':'You cover the detected skills. Prepare examples from your projects.'
 return <Modal title="Internship match" close={close}>
   <div className="employer"><Logo name={row.x}/><div><strong>{row.x}</strong><div className="caption">{row.l}</div></div></div>
   <h3>{row.t}</h3>
   {m.groups.length>0?<div className="scorebox">
    {m.percent!==null?<><div className="between"><strong>{m.percent}% skill match</strong>
      <span>{m.hits.length} of {m.groups.length} groups</span></div>
      <progress max={m.groups.length} value={m.hits.length} aria-label="Skill match"/></>:<strong>Select skills below to see your match.</strong>}
    <p>Each skill group counts equally. One matching language covers an identified alternative group. The score measures skills mentioned in the posting, including optional ones. Hiring odds depend on the applicant pool and the employer’s assessment.</p>
   </div>:<p>Too few skills detected to calculate a match. Review the original role for requirements.</p>}
   <div className="between"><h4>Skills you have</h4><button className="link" onClick={edit}><SlidersHorizontal size={15}/>My skills</button></div>
   <div className="group-list">{m.groups.map(group=><div key={group[0]} className="chips">
    {group.length>1&&<span className="caption">One of</span>}
    {group.map(s=><Choice key={s} name={s} on={profile.skills.includes(s)} click={()=>update({...profile,skills:toggle(profile.skills,s)})}/>)}
   </div>)}</div>
   <p className="caption">Selecting a skill updates your profile for all internships on this device.</p>
   <h4><ListChecks size={19}/>Eligibility check</h4>
   {row.eligibility&&<p>{row.eligibility}</p>}
   <p>Check the degree, graduation year, location, work authorisation and availability in the <External item={row}>original posting</External>. Do you meet the mandatory requirements?</p>
   <div className="chips">{([['unknown','Not sure'],['eligible','Yes'],['blocked','No']] as [Check,string][]).map(([id,t])=>
    <Choice key={id} name={t} on={state===id} click={()=>update({...profile,checks:{...profile.checks,[row.u]:id}})}/>)}</div>
   <p className="advice">{response}</p>
   {m.percent!==null&&m.gaps.length>0&&<><h4>Explore gaps</h4><div className="chips">{m.gaps.flat().map(s=><button key={s} aria-label={'Study '+s} className="light" onClick={()=>learn(s)}><Route size={15}/>{s}</button>)}</div></>}
   <div className="actions"><button className="light" onClick={()=>learn(m.gaps[0]?.[0]||'')}><Route size={17}/>Roadmap</button><External item={row}>View role</External></div>
 </Modal>
}
