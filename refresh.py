"""Daily public feed refresh. Run at repository root with Python 3 and curl."""
import argparse
import concurrent.futures
from urllib.parse import urlsplit
import datetime as dt
import email.utils
import html
import json
import pathlib
import re
import transport
import xml.etree.ElementTree as ET
from match import PATHS, skills
import ambassadors
import btech
import certificates

boards=json.loads(pathlib.Path('content/companies.json').read_text(encoding='utf-8'))
sources={x:('greenhouse',k,'https://boards-api.greenhouse.io/v1/boards/'+k+'/jobs?content=true') for x,k in boards['greenhouse'].items()}
sources.update({x:('ashby',x,'https://api.ashbyhq.com/posting-api/job-board/'+x) for x in boards['ashby']})
sources.update({x:('lever',k,'https://api.lever.co/v0/postings/'+k+'?mode=json') for x,k in boards['lever'].items()})
sources['Amazon']=('amazon','amazon','https://www.amazon.jobs/en/search.json?offset=0&result_limit=100&base_query=')
companies=sorted(sources)
sources.update({
    'HP LIFE':('hp','map','https://www.life-global.org/sitemap.xml'),
    'Microsoft':('ms','learn.microsoft.com','https://learn.microsoft.com/api/catalog?type=modules'),
    'TechCrunch':('news','techcrunch.com','https://techcrunch.com/feed/'),
    'The Verge':('news','www.theverge.com','https://www.theverge.com/rss/index.xml')
})
INTERN=re.compile(r'\b(?:interns?|internships?|co[- ]op|apprentice(?:ship)?|trainee)\b',re.I)
INDIA=re.compile(r'\b(?:india|bengaluru|bangalore|chennai|delhi|hyderabad|gurugram|gurgaon|mumbai|pune|noida|ahmedabad|kolkata|kochi|chandigarh|jaipur)\b',re.I)

def download(url):
    return transport.get(url)

def amazon(url):
    jobs=[]
    for query in ('intern&country=IND','software+intern','machine+learning+intern'):
        for j in json.loads(download(url+query))['jobs']:
            if not INTERN.search(j['title']):continue
            day=dt.datetime.strptime(j['posted_date'].strip(),'%B %d, %Y').date().isoformat()
            location=j['location']
            if j['country_code']=='IND':location=location.removeprefix('IN, ')+', India'
            body='Basic qualifications: '+' '.join((j.get(k) or '').split('Our inclusive culture')[0] for k in ('basic_qualifications','preferred_qualifications','description'))
            jobs.append((j['title'],'https://www.amazon.jobs'+j['job_path'],location,day,'Posted',body))
    return jobs

def jobs(kind,data):
    for j in data if kind=='lever' else data['jobs']:
        title=(j['text'] if kind=='lever' else j['title']).strip()
        typ=j.get('employmentType') or j.get('categories',{}).get('commitment','')
        if not j.get('isListed',True) or not (ambassadors.student_role(title) or INTERN.search(title) or typ in ('Intern','Internship')):continue
        if kind=='greenhouse':
            yield title,j['absolute_url'],j['location']['name'],j['updated_at'],'Updated',j.get('content','')
        elif kind=='ashby':
            loc=j.get('location') or ''
            if j.get('isRemote') and 'remote' not in loc.lower():loc='Remote · '+loc
            yield title,j['jobUrl'],loc,j['publishedAt'],'Posted',j.get('descriptionPlain','')
        else:
            loc=j['categories'].get('location','')
            if j.get('country')=='IN' and 'india' not in loc.lower():loc+=', India'
            if j.get('workplaceType')=='remote' and 'remote' not in loc.lower():loc='Remote · '+loc
            day=dt.datetime.fromtimestamp(j['createdAt']/1000,dt.timezone.utc).date().isoformat()
            body=(j.get('descriptionPlain') or '')+' '+' '.join(l.get('content','') for l in j.get('lists',[]))
            yield title,j['hostedUrl'],loc,day,'Posted',body

def harvest(x,today):
    kind,key,url=sources[x]
    out=[]
    def add(k,t,u,l,d,tag,**extra):
        if safe_url(u) and d[:10]<=today:
            out.append(dict(k=k,t=html.unescape(t).strip(),u=u,l=l,d=d[:10],tag=tag,x=x,**extra))
    if x in companies:
        records=amazon(url) if kind=='amazon' else jobs(kind,json.loads(download(url)))
        for t,u,l,d,tag,desc in records:
            if not l:l='See posting for location'
            if ambassadors.student_role(t):
                if safe_url(u) and d[:10]<=today:
                    # Job board edit dates should not be mistaken for announcement dates.
                    stamp=d if tag=='Posted' else ''
                    out.append(ambassadors.board_program(x,t,u,l,stamp,desc,today,bool(INDIA.search(l))))
                continue
            degree=btech.eligibility(t,desc,today)
            if not degree:continue
            found,alt=skills(t,desc,x)
            add(0,t,u,l,d,tag,**degree,description=certificates.clean(html.unescape(desc or ''))[:450],skills=found,alt=alt,india=bool(INDIA.search(l)),remote=bool(re.search(r'\bremote\b',l+' '+t,re.I)))
        return out
    b=download(url)
    if kind=='hp':
        for j in ET.fromstring(b):
            u=j.findtext('{*}loc')
            m=re.search(r'/course/(\d+)-(.*)',u)
            if m:
                name=m[2].replace('-',' ').strip().title().replace('Ai ','AI ').replace('(Cx)','(CX)')
                add(1,name,u,'Completion certificate',j.findtext('{*}lastmod') or '','Free certificate',id='hp'+m[1],ai=bool(certificates.AI.search(name)),certificate='Finish all course activities in your HP LIFE account to earn the completion certificate.',info='https://www.life-global.org/')
    elif kind=='ms':
        modules=sorted(json.loads(b)['modules'],key=lambda m:m['last_modified'],reverse=True)
        relevant=re.compile(r'python|data science|machine learning|cloud|github|git |generative ai|artificial intelligence|java|typescript|sql|kubernetes|power bi|c#|security|linux|data analy|visual studio|database|copilot|azure ai',re.I)
        priority=sorted((m for m in modules[350:] if relevant.search(m['title'])),key=lambda m:m.get('popularity') or 0, reverse=True)
        for m in modules[:350]+priority[:400]:
            if '/describe-cloud-compute/' in m['url']:continue
            add(1,m['title'],m['url'],str(m['duration_in_minutes'])+' min · '+m['levels'][0].title(),m['last_modified'],'Free module',description=certificates.clean(m.get('summary') or '')[:450],duration=str(m['duration_in_minutes'])+' min')
    else:
        for j in ET.fromstring(b).findall('.//item' if x=='TechCrunch' else '{*}entry'):
            if x=='TechCrunch':
                add(2,j.findtext('title'),j.findtext('link'),'Technology',email.utils.parsedate_to_datetime(j.findtext('pubDate')).isoformat(),'Published')
            else:
                add(2,j.findtext('{*}title'),j.find('{*}link').get('href'),'Technology',j.findtext('{*}published'),'Published')
    if not out:raise ValueError('Empty learning or news feed')
    return out

def curated_courses():
    # Keep reviewed labels, certificate requirements and stable roadmap IDs on every refresh.
    catalogue=json.loads(pathlib.Path('content/courses.json').read_text(encoding='utf-8'))
    default_labels={'Free module':'Self-paced module','Free course':'Self-paced course','Free resource':'Learning resource'}
    certificate_labels={
        'Harvard CS50':'Free CS50 certificate · Assessment required',
        'TCS iON':'Self-paced · Assessments','Kaggle':'Practical exercises',
        'Hugging Face':'Hands-on assignments','HubSpot Academy':'6-week bootcamp',
        'Elements of AI':'Exercises and peer reviews'
    }
    for key,course in catalogue.items():
        if course['tag']=='Free certificate':
            if course['x']=='Harvard CS50':
                course.update(certificate='Meet the course assessment requirements for the free CS50 award. The verified edX option costs extra.',info=course['u']+'certificate/')
            if not course.get('certificate','').strip():
                raise ValueError(f'Missing completion rules for {key}')
            course.setdefault('l',certificate_labels.get(course['x'],'Self-paced'))
        else:
            course.setdefault('l',default_labels[course['tag']])
        yield dict(course,k=1,d='',id=key,curated=True)

def india_today():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=5,minutes=30))).date().isoformat()

class CoverageError(RuntimeError):
    pass

def refresh(old):
    today=india_today()
    def fetch(x):
        try:
            rows=harvest(x,today)
            print(x,len(rows),flush=True)
            return x,rows,True
        except Exception as e:
            print('Unavailable:',x,str(e)[:110],flush=True)
            kinds={'ms':{1},'hp':{1},'news':{2}}.get(sources[x][0],{0,3})
            rows=[i.copy() for i in old['items'] if i['x']==x and i['k'] in kinds
                  and not i.get('curated') and (i['k']!=3 or i.get('auto'))]
            for row in rows:
                if row['k']==3:row['tag']='Check dates'
            return x,rows,False
    with concurrent.futures.ThreadPoolExecutor(7) as pool:
        results=list(pool.map(fetch,sources))
    if sum(1 for x,_,success in results if x in companies and success)<len(companies)*0.6:
        raise CoverageError('Fewer than 60% of employer boards responded. Keeping the previous snapshot.')
    items={item['u']:item for _,rows,_ in results for item in rows}
    verified,ok=certificates.update(old,today,download)
    for entry in verified:items[entry['u']]=entry
    board={u:r for u,r in items.items() if r['k']==3}
    failed=[x for x,_,success in results if not success]
    for entry in ambassadors.programs(old,board,failed,today,download):
        items[entry['u']]=entry
    for entry in curated_courses():
        items[entry['u']]=entry
    if not all(any(i['k']==k for i in items.values()) for k in range(4)):
        raise CoverageError('A whole category is missing')
    if not ok:failed.append('Simplilearn')
    return dict(version=3,date=today,items=list(items.values()),paths=PATHS,companies=companies,
        ok=[x for x,_,success in results if success]+(['Simplilearn'] if ok else []),failed=failed)

def safe_url(value):
    if not isinstance(value,str) or not value.startswith('https://') or re.search(r'[\s\\\x00-\x1f]',value):
        return False
    try:
        parsed=urlsplit(value)
        return bool(parsed.hostname and '.' in parsed.hostname and parsed.username is None and
                    parsed.port in (None,443))
    except ValueError:
        return False

def validate(feed):
    """Check the same invariants for packaged, cached and freshly fetched data."""
    if not isinstance(feed,dict) or feed.get('version')!=3 or not isinstance(feed.get('items'),list):
        raise ValueError('Invalid feed format')
    day=feed['date']
    dt.date.fromisoformat(day)
    if day>india_today():
        raise ValueError('Snapshot cannot be dated in the future')
    for key in ('companies','ok','failed'):
        if not isinstance(feed.get(key),list) or not all(isinstance(v,str) for v in feed[key]):
            raise ValueError('Invalid source list')
    urls,ids,kinds=set(),set(),set()
    for i,r in enumerate(feed['items']):
        if not isinstance(r,dict) or type(r.get('k')) is not int or r['k'] not in range(5):
            raise ValueError(f'Invalid item category at {i}')
        if not all(isinstance(r.get(k),str) and r[k].strip() for k in ('t','l','x','tag')):
            raise ValueError(f'Missing description at {i}')
        if not safe_url(r.get('u')) or ('info' in r and not safe_url(r['info'])) or r['u'] in urls:
            raise ValueError(f'Invalid or repeated link at {i}')
        if not isinstance(r.get('d'),str) or (r['d'] and dt.date.fromisoformat(r['d'])>dt.date.fromisoformat(day)):
            raise ValueError(f'Invalid date at {i}')
        if r['k']==0 and (r.get('btech') not in ('explicit','related') or not isinstance(r.get('eligibility'),str) or not r['eligibility'].strip()):
            raise ValueError(f'Missing undergraduate engineering evidence at {i}')
        if 'source' in r and not safe_url(r['source']):raise ValueError('Invalid origin')
        for field in ('first','verified','companyFirst','published','linkChecked'):
            if r.get(field) and dt.date.fromisoformat(r[field])>dt.date.fromisoformat(day):
                raise ValueError('Future metadata')
        for field in ('start','deadline','endOfEvent'):
            if r.get(field):dt.date.fromisoformat(r[field])
        if r.get('id'):
            if r['id'] in ids:raise ValueError(f'Duplicate course ID at {i}')
            if r['k']==1:ids.add(r['id'])
        if r['tag']=='Free certificate' and (r['k']!=1 or not isinstance(r.get('certificate'),str) or not r['certificate'].strip()):
            raise ValueError(f'Missing certificate requirements at {i}')
        if any(k in r and type(r[k]) is not bool for k in ('india','remote','exam','ai','curated','auto')):
            raise ValueError(f'Invalid flags at {i}')
        if 'topics' in r and not isinstance(r['topics'],str):raise ValueError(f'Invalid topics at {i}')
        if r['k']==3 and not ambassadors.verify(r,day):raise ValueError(f'Invalid student program at {i}')
        kinds.add(r['k'])
        urls.add(r['u'])
    if not set(range(4)).issubset(kinds) or not feed['paths'] or not all(p['start'] in ids and p['apply'] in ids for p in feed['paths'].values()):
        raise ValueError('Missing category or broken skill roadmap')
    return feed

def read_feed(path):
    return validate(json.loads(path.read_text(encoding='utf-8')))

def previous_snapshot(seed,cache):
    base=read_feed(seed)
    if cache and cache.is_file():
        try:
            previous=read_feed(cache)
            if previous['date']>=base['date']:
                print('Using previous GitHub snapshot from',previous['date'])
                return previous
        except (OSError,ValueError,TypeError,KeyError,AttributeError):
            print('Ignoring damaged cache. Using the snapshot supplied with this project.')
    return base

def save_snapshot(path,data):
    validate(data)
    pending=path.with_suffix('.tmp')
    pending.write_text(json.dumps(data,separators=(',',':')),encoding='utf-8')
    pending.replace(path)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true',help='Validate the bundled snapshot offline')
    if not parser.parse_args().check:
        import pipeline
        return pipeline.run()
    data=read_feed(pathlib.Path('public/feed.json'))
    counts=[sum(r['k']==k for r in data['items']) for k in range(5)]
    print(f"{data['date']} • {counts[0]} internships • {counts[1]} learning items • {counts[2]} headlines • {counts[3]} student programs")
    print('Unavailable or cached sources:',', '.join(data['failed']) or 'none')

if __name__=='__main__':
    main()
