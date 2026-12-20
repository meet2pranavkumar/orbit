import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import {windowMatch,match,rank,results,blank,roleStatus,courseFilter,courseHash,courseProviders,type Data} from '../app/model'
import {siteFiles,readSaved,readProfile} from '../app/session'

async function test(){
 const snapshot=readFileSync('public/feed.json','utf8')
 const data:Data=JSON.parse(snapshot)
 const jobs=data.items.filter(r=>r.k===0)
 const r={...jobs[0],skills:['Python','C++','SQL'],alt:[['Python','C++']]}
 assert.equal(match(r,[]).percent,null)
 assert.equal(match(r,['Python','C++']).percent,50)
 assert.equal(match(r,['C++','SQL']).percent,100)
 assert.equal(match({...r,skills:[]},['SQL']).percent,null)
 assert.deepEqual(rank([{...r,skills:['SQL','SQL']},r])[0],['SQL',2])
 const profile={...blank,skills:['Python']}
 const named=results(jobs,'','','B.Tech named','Featured',profile)
 assert.deepEqual(new Set(named),new Set(jobs.filter(j=>j.btech==='explicit')))
 const india=results(jobs,'','', 'India','Best match',profile)
 assert.equal(india.length,jobs.filter(j=>j.india).length)
 assert.equal(results(data.items.filter(i=>i.k===1),'','','Free certificate','Featured',profile).length,data.items.filter(i=>i.tag==='Free certificate').length)
 const courses=data.items.filter(i=>i.k===1)
 const ai=results(courses,'','','AI certificates','Featured',profile)
 assert.ok(ai.length&&ai.every(i=>i.ai&&i.tag==='Free certificate'))
 assert.equal(ai.length,courses.filter(i=>i.ai&&i.tag==='Free certificate').length)
 const certs=results(courses,'','','Free certificate','Featured',blank)
 const counts=courseProviders(courses,'Free certificate')
 assert.equal([...counts.values()].reduce((a,b)=>a+b,0),certs.length)
 assert.deepEqual(new Set(certs.slice(0,counts.size).map(c=>c.x)),new Set(counts.keys()))
 const secondRound=[...counts].filter(([,n])=>n>1).map(([name])=>name)
 assert.deepEqual(new Set(certs.slice(counts.size,counts.size+secondRound.length).map(c=>c.x)),new Set(secondRound))
 for(const filter of ['All','Free certificate','AI certificates']){
   assert.equal(courseFilter(courseHash(filter)),filter)
   for(const [org,n] of courseProviders(courses,filter)){
     const filtered=results(courses,'',org,filter,'Featured',blank)
     assert.equal(filtered.length,n)
     assert.ok(filtered.every(c=>c.x===org))
   }
 }
 assert.ok(results(courses,'RAG','OpenAI','AI certificates','Featured',blank).some(c=>c.id==='openai-api'))
 assert.ok(results(courses,'certification exam','Oracle','Free certificate','Featured',blank).every(c=>c.exam))
 assert.equal(courseProviders(courses,'AI certificates').has('Microsoft'),false)
 const roles=[...data.items.filter(i=>i.k===3),{...r,k:3,x:'Demo',tag:'Open',india:true}]
 const open=results(roles,'','','Open','Featured',profile,true)
 assert.equal(open.length,roles.filter(i=>i.india&&i.tag==='Open').length)
 assert.ok(open.length)
 assert.equal(results(roles,'','AWS','Open','Featured',profile).length,roles.filter(i=>i.x==='AWS'&&i.tag==='Open').length)
 assert.equal(results(roles,'','','All','Featured',profile)[0].tag,'Open')
 const indiaMidnight=Date.parse('2026-12-19T18:30:00Z')
 const dated={...r,first:'2026-12-20',deadline:'2026-12-26',tag:'Open'}
 assert.ok(windowMatch(dated,'Added Today',indiaMidnight))
 assert.ok(!windowMatch(dated,'Added Today',indiaMidnight-1))
 assert.ok(windowMatch(dated,'Closing Soon',indiaMidnight))
 assert.ok(windowMatch(dated,'Added This Week',indiaMidnight+6*86400000))
 assert.ok(!windowMatch(dated,'Added This Week',indiaMidnight+7*86400000))
 const sample={...roles[0],checked:'2026-12-18',tag:'Open',reviewAfter:undefined,endOfEvent:undefined,deadline:'2026-12-20',until:undefined}
 assert.equal(roleStatus(sample,Date.parse('2026-12-20T18:29:00Z')),'Open')
 assert.equal(roleStatus(sample,Date.parse('2026-12-20T18:30:00Z')),'Closed')
 assert.equal(roleStatus({...sample,until:'2026-12-21T07:59:59Z'},Date.parse('2026-12-21T07:30:00Z')),'Open')
 assert.equal(roleStatus({...sample,until:'2026-12-21T07:59:59Z'},Date.parse('2026-12-21T08:00:00Z')),'Closed')
 assert.equal(roleStatus({...sample,deadline:undefined},Date.parse('2026-12-28T00:00:00Z')),'Check dates')
 const site=siteFiles('https://example.github.io/my-project/#certificates')
 assert.equal(site.feed,'https://example.github.io/my-project/feed.json')
 assert.equal(siteFiles('https://example.github.io/my-project/index.html#news').feed,site.feed)
 assert.equal(siteFiles('https://example.org/').feed,'https://example.org/feed.json')
 assert.notEqual(site.key('saved'),siteFiles('https://example.github.io/other/').key('saved'))
 assert.deepEqual(readSaved([r,{...r,u:'javascript:void(0)'},{...r,info:'data:text/html,bad'},null]),[r])
 assert.deepEqual(readProfile(null),blank)
 assert.deepEqual(readProfile(profile),profile)
 console.log('Passed skill matching, filters, certificate search, deadlines, project URLs and local storage tests')
}
test().catch(e=>{console.error(e);process.exitCode=1})
