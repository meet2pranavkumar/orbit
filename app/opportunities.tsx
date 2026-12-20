import {Award, CalendarDays, Clock3, GraduationCap, MapPin, UsersRound} from 'lucide-react'
import {date,type Row} from './model'
import {Signals,Logo,External,Save,Modal,type Marks} from './ui'

function Badge({status}:{status:string}){
 return <span className={'program-status '+(status==='Open'?'yes':status==='Upcoming'?'soon':status==='Closed'?'ended':'unknown')}>{status}</span>
}
function Deadline({row}:{row:Row}){
 if(!row.deadline)return <span>{row.d?'Announced '+date(row.d):'Checked '+date(row.checked!)}</span>
 if(row.until){
  const end=new Date(row.until).toLocaleString('en-IN',{day:'numeric',month:'short',year:'numeric',hour:'numeric',minute:'2-digit',timeZone:'Asia/Kolkata'})
  return <span>{row.tag==='Closed'?'Closed ':'Due '}{end} IST</span>
 }
 return <span>{row.tag==='Closed'?'Closed ':row.tag==='Open'?'Apply by ':'Listed deadline '}{date(row.deadline)}</span>
}
type Props={row:Row,marks:Marks,show:(r:Row)=>void}
export function Program({row,marks,show}:Props){
 return <article className="program">
   <div className="top"><Logo name={row.x}/>{row.x}<Save item={row} marks={marks}/></div>
   <Signals row={row}/>
   <h2><button onClick={()=>show(row)}>{row.t}</button></h2>
   <div className="program-meta"><Badge status={row.tag}/><span><MapPin size={15}/>{row.l}</span></div>
   <div className="time"><Clock3 size={15}/>{row.commitment}</div>
   <p>{row.eligibility}</p>
   <footer><CalendarDays size={15}/><Deadline row={row}/><button className="link" onClick={()=>show(row)}>Requirements</button></footer>
 </article>
}
export function Certificate({row,marks,show}:Props){
 return <article className="cert">
   <div className="top"><Logo name={row.x}/>{row.x}<Save item={row} marks={marks}/></div>
   <Signals row={row}/>
   <h2><External item={row}>{row.t}</External></h2>
   <div className="loc"><GraduationCap size={17}/>{row.l}</div>
   <div className="cert-label"><Award size={16}/>{row.exam?'Free certification exam':'Free certificate'}{row.ai&&<span>AI &amp; ML</span>}</div>
   <footer><button className="link" onClick={()=>show(row)}>How to earn it</button><External item={row}>View course</External></footer>
 </article>
}
export function OpportunityDetails({row,marks,close}:{row:Row,marks:Marks,close:()=>void}){
 const program=row.k===3
 return <Modal title={program?'Student ambassadors':row.exam?'Free certification exam':'Free certificate'} close={close}>
   <div className="employer"><Logo name={row.x}/><strong>{row.x}</strong><Save item={row} marks={marks}/></div>
   <h3>{row.t}</h3>
   {program?<><div className="program-meta detail"><Badge status={row.tag}/><span><MapPin size={15}/>{row.l}</span></div>
    <div className="window">
      <strong><CalendarDays size={17}/><Deadline row={row}/></strong>
      <p>{row.tag==='Closed'&&!row.timing?.includes('closed')?'This intake has ended. Check the source for the next round.':row.tag==='Check dates'&&/applications (are )?open|open applications|will reopen|registration without|rolling review/i.test(row.timing||'')?'The current intake needs confirmation. Check the official page before applying.':row.timing}</p>
    </div>
    <h4><GraduationCap size={18}/>Eligibility</h4><p>{row.eligibility}</p>
    <h4>Application requirements</h4><p>{row.requirements}</p>
    <h4><UsersRound size={18}/>What you’ll do</h4><p>{row.work}</p>
    <p className="time"><Clock3 size={16}/>{row.commitment}</p>
    <div className="caption">Source checked {date(row.checked!)}{row.d&&row.deadline?' · Announced '+date(row.d):''}</div>
   </>:<>
    <div className="cert-label detail"><Award size={16}/>{row.exam?'Free certification exam':'Free certificate'}{row.ai&&<span>AI &amp; ML</span>}</div>
    <p className="time"><Clock3 size={16}/>{row.l}</p>
    <h4>How to earn it</h4><p>{row.certificate}</p>
    <p className="caption">{row.checked&&<>Source checked {date(row.checked)}. </>}{row.exam?'The listed certification exam is free.':'Optional upgrades and separate professional exams may cost extra.'}</p>
   </>}
   <div className="actions resource-actions">
    {row.info&&<a href={row.info} target="_blank" rel="noopener noreferrer">{program?'Program details':'Provider details'}</a>}
    <External item={row}>{program?(row.tag==='Open'?'Application page':'Check official page'):'Start course'}</External>
   </div>
 </Modal>
}
