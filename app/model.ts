export type Row={
  x:string,t:string,l:string,d:string,k:number,u:string,tag:string,
  published?:string,first?:string,companyFirst?:string,verified?:string,pending?:boolean,source?:string,description?:string,
  stipend?:string,duration?:string,mode?:string,fees?:string,certificateCost?:string,
  btech?:'explicit'|'related',eligibility?:string,requirements?:string,work?:string,commitment?:string,timing?:string,
  checked?:string,deadline?:string,until?:string,reviewAfter?:string,endOfEvent?:string,info?:string,
  ai?:boolean,certificate?:string,auto?:boolean,exam?:boolean,topics?:string,
  skills?:string[],alt?:string[][],id?:string,india?:boolean,remote?:boolean,curated?:boolean
}
export type Path={start:string,apply:string,task:string}
export type Data={version:number,updated?:string,items:Row[],date:string,ok:string[],failed:string[],paths:Record<string,Path>,companies:string[]}
export type Check='unknown'|'eligible'|'blocked'
export type Profile={skills:string[],checks:Record<string,Check>,done:string[]}
export const blank:Profile={skills:[],checks:{},done:[]}

export function toggle<T>(items:T[],value:T){
  return items.includes(value)?items.filter(i=>i!==value):[...items,value]
}
export function match(row:Row,skills:string[]){
  const groups=(row.skills||[]).flatMap(name=>{
    const either=row.alt?.find(g=>g.includes(name))
    return either ? (either[0]===name?[either]:[]) : [[name]]
  })
  const hits=groups.filter(group=>group.some(s=>skills.includes(s)))
  const gaps=groups.filter(g=>!hits.includes(g))
  const percent=groups.length && skills.length?Math.round(100*hits.length/groups.length):null
  return {groups,hits,gaps,percent}
}
export function rank(rows:Row[]){
  const counts=new Map<string,number>()
  for(const row of rows)for(const s of new Set(row.skills))counts.set(s,(counts.get(s)||0)+1)
  return [...counts].sort(([a,n],[b,m])=>m-n||a.localeCompare(b))
}
export const date=(s:string)=>new Date(s+'T00:00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'})
export function roleStatus(r:Row,now=Date.now()){
  if(r.k!==3)return r.tag
  // Date-only deadlines are shown through their calendar day in India.
  const today=new Date(now+19800000).toISOString().slice(0,10)
  if(r.tag==='Closed'||(r.until?now>Date.parse(r.until):r.deadline&&today>r.deadline)
     ||(r.endOfEvent&&today>r.endOfEvent))return 'Closed'
  if((r.reviewAfter&&today>r.reviewAfter)||
      (r.tag==='Open'&&(!r.checked||now-Date.parse(r.checked+'T00:00:00+05:30')>=8*86400000)))return 'Check dates'
  return r.tag
}
export const freeCert=(r:Row)=>r.k===1&&r.tag==='Free certificate'
export const aiCert=(r:Row)=>freeCert(r)&&r.ai
export const courseFilters=['All','Free certificate','AI certificates','Free course','Free module','Free resource']
export function matchesCourse(r:Row,filter:string){
  return filter==='All'||(filter==='AI certificates'?aiCert(r):r.tag===filter)
}
export function courseProviders(courses:Row[],filter:string){
  const counts=new Map<string,number>()
  for(const row of courses)if(matchesCourse(row,filter))counts.set(row.x,(counts.get(row.x)||0)+1)
  return new Map([...counts].sort(([a],[b])=>a.localeCompare(b)))
}
export function courseHash(filter:string){
  return filter==='AI certificates'?'#ai-certificates':filter==='Free certificate'?'#certificates':'#courses'
}
export function courseFilter(hash:string){
  return hash==='#ai-certificates'?'AI certificates':hash==='#certificates'?'Free certificate':'All'
}
const statusRank=['Open','Upcoming','Check dates','Closed']
export function results(group:Row[],query:string,org:string,filter:string,sort:string,profile:Profile,indiaOnly=false){
  const words=query.trim().toLowerCase().split(/\s+/)
  const rows=group.filter(i=>(!org||i.x===org)&&(!indiaOnly||i.india)&&
    words.every(w=>[i.t,i.l,i.x,i.tag,i.description,i.mode,i.stipend,i.topics,i.exam?'certification exam':'',i.ai?'AI artificial intelligence':'',i.eligibility,i.requirements,i.work,i.commitment,...(i.skills||[])].join(' ').toLowerCase().includes(w))&&
    (filter==='All'||(filter==='India'?i.india:filter==='Remote'?i.remote:filter==='B.Tech named'?i.btech==='explicit':matchesCourse(i,filter))))
  if(group[0]?.k===3){
    const due=(r:Row)=>r.until||(r.deadline?r.deadline+'T23:59':'9999')
    return rows.sort((a,b)=>{
      if(sort==='A–Z')return a.x.localeCompare(b.x)
      if(sort==='Latest announced')return b.d.localeCompare(a.d)||a.x.localeCompare(b.x)
      return statusRank.indexOf(a.tag)-statusRank.indexOf(b.tag)||due(a).localeCompare(due(b))||b.d.localeCompare(a.d)||a.x.localeCompare(b.x)
    })
  }
  const score=(r:Row)=>profile.checks[r.u]==='blocked'?-2:match(r,profile.skills).percent??-1
  rows.sort((a,b)=>sort==='A–Z'?a.t.localeCompare(b.t):
    (sort==='Best match'&&score(b)-score(a))||
    (sort==='Featured'&&Number(!!b.curated)-Number(!!a.curated))||
    (sort==='Featured'&&a.k===1&&(b.checked||'').localeCompare(a.checked||''))||
    b.d.localeCompare(a.d)||a.t.localeCompare(b.t))
  if(sort!=='Featured')return rows
  if(group[0]?.k===1){
    // Give each provider a place in every round, even beyond the first page.
    const next=new Map<string,number>(),rounds:Row[][]=[]
    for(const row of rows){
      const n=next.get(row.x)??0
      if(!rounds[n])rounds[n]=[]
      rounds[n].push(row)
      next.set(row.x,n+1)
    }
    return rounds.flat()
  }
  const seen=new Set<string>(),leading:Row[]=[],rest:Row[]=[]
  for(const row of rows){
    if(seen.has(row.x))rest.push(row)
    else{leading.push(row);seen.add(row.x)}
  }
  return [...leading,...rest]
}

export function windowMatch(row:Row,period:string,now=Date.now()){
  const day=(offset=0)=>new Date(now+19800000+offset*86400000).toISOString().slice(0,10)
  if(period==='Added Today')return row.first===day()
  if(period==='Added This Week')return !!row.first&&row.first>=day(-6)&&row.first<=day()
  if(period==='Closing Soon')return row.tag!=='Closed' && !!row.deadline &&
    (row.until?Date.parse(row.until)>=now&&Date.parse(row.until)<=now+7*86400000:row.deadline>=day()&&row.deadline<=day(7))
  return true
}
