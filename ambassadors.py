"""Merge employer board results, reviewed programs and optional manual reviews."""
import datetime as dt
import html
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
import concurrent.futures

ROLE=re.compile(r'\b(?:(?:student|university|college|campus)(?:[ -](?:brand|community|tech|crew|program|developer|marketing|ai)){0,2}[ -](?:ambassadors?|leads?|leaders?|partners?|representatives?|reps?|advocates?|experts?)|ambassador[ -](?:student|campus))\b',re.I)
NOT_STUDENT=re.compile(r'\b(?:director|manager|recruiter|head|managerial|coordinator)\b.{0,25}\b(?:ambassadors?|student program)\b|ambassador program manager',re.I)
def student_role(title):
    return bool(ROLE.search(title) and not NOT_STUDENT.search(title))

# These checks can renew a reviewed status, but cannot infer a new cohort or deadline.
SIGNALS={
 'AWS':('applications are open','january 24, 2027','start a new group'),
 'InternDoor':('applications open now','2026 to 2030'),
 'Turtle Techsai':('apply by 31 december 2026','start your application'),
 'Edzy':('applications open','founding cohort 2026'),
 'nabh.cloud':('submit application','1 january 2027'),
 'Priodemy':('apply for campus ambassador','what we look for'),
 'Reskilll':('applications open','2026 cohort'),
 'Cynchrony':('applications open','2026 cohort'),
 'StayZ':('applications open for 2026 cohort',),
 'Wolfram':('apply now','student ambassador initiative'),
 'FundEx Global':('applications reviewed weekly','submit application','2027'),
 'Cursor':('applications will reopen in january',),
 'GitHub':('applications to the program open every july',),
}
def live_signal(row,download):
    try:
        raw=download(row['u']).decode('utf-8','ignore')
        body=re.sub(r'<(script|style)[^>]*>.*?</\1>',' ',raw,flags=re.S|re.I)
        text=' '.join(html.unescape(re.sub('<[^>]*>',' ',body)).casefold().split())
        if re.search(r'(?:applications|registrations) (?:are |now |have )?(?:closed|ended)\b|no longer accepting applications',text):
            return False
        return all(p in text for p in SIGNALS[row['x']])
    except Exception:
        return False

def board_program(name,title,url,place,stamp,body,today,india):
    # New board hits remain unconfirmed until reviewed against the company listing.
    text=html.unescape(re.sub('<[^>]*>',' ',html.unescape(body or '')))
    hours=re.search(r'\b\d{1,2}(?:\s*[-–]\s*\d{1,2})?\s*(?:hours?|hrs?)\s*(?:per|a|/)\s*week\b',text,re.I)
    degree=re.search(r'\b(undergraduate|graduate|university|college) students?\b',text,re.I)
    return dict(x=name,t=title,u=url,l=place,d=stamp[:10],k=3,tag='Check dates',india=india,board=True,auto=True,checked=today,
      eligibility=('The employer mentions '+degree[0].lower()+'. ' if degree else '')+'Confirm enrolment, institution and location rules in the listing.',
      commitment=hours[0] if hours else 'Check the employer listing',
      requirements='Read the employer’s requirements and confirm the current intake before applying.',
      work='See the role description for the full list of campus duties.',
      timing='Discovered on the company board. Dates and eligibility have not yet been reviewed.')

def verify(row,today):
    if not isinstance(row,dict):return False
    if not all(isinstance(row.get(k),str) and 0<len(row[k])<=600 for k in
        ('x','t','u','l','tag','checked','eligibility','requirements','work','timing','commitment')):return False
    if row['tag'] not in ('Open','Upcoming','Check dates','Closed') or type(row.get('india'))!=bool:return False
    try:
        for key in ('u','info'):
            if key not in row:continue
            url=urlsplit(row[key])
            if url.scheme!='https' or url.username or not url.hostname or '.' not in url.hostname:return False
        for key in ('checked','deadline','d','endOfEvent','reviewAfter'):
            if row.get(key):dt.date.fromisoformat(row[key])
        if row.get('until') and not dt.datetime.fromisoformat(row['until']).tzinfo:return False
        return row['checked']<=today and (row.get('d') or '')<=today
    except (ValueError,TypeError):
        return False

def effective(row,today):
    if row['tag']=='Closed':return 'Closed'
    end=row.get('deadline') or row.get('endOfEvent')
    if row.get('until'):
        end=dt.datetime.fromisoformat(row['until']).astimezone(dt.timezone(dt.timedelta(hours=5,minutes=30))).date().isoformat()
    if end and today>end:return 'Closed'
    if row.get('reviewAfter') and row['reviewAfter']<today:return 'Check dates'
    if row['tag']=='Open' and (dt.date.fromisoformat(today)-dt.date.fromisoformat(row['checked'])).days>7:
        return 'Check dates'
    return row['tag']

def programs(old,board,failed,today,download,review_file=Path('content/review.json')):
    seeds=json.loads(Path('content/ambassadors.json').read_text(encoding='utf-8'))
    catalog={r['u']:r for r in seeds}
    # Only fixed, reviewed source URLs are fetched automatically.
    checks=[r for r in seeds if r['x'] in SIGNALS and r['checked']<today and effective(r,today)!='Closed']
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        fresh=dict(zip([r['u'] for r in checks],pool.map(lambda r:live_signal(r,download),checks)))
    for r in old['items']:
        if r['k']!=3 or r.get('auto') or not verify(r,today):continue
        if r['u'] not in catalog or r['checked']>catalog[r['u']]['checked']:
            catalog[r['u']]=r.copy()
    for url,r in catalog.items():
        if url in fresh:
            seed=next(s for s in seeds if s['u']==url)
            # Only restore a previously reviewed status when the expected text reappears.
            # A manual change to an uncertain status must not be undone by a later fetch.
            if fresh[url]:
                if r.get('pendingSignal') and r['tag']=='Check dates':
                    r['tag']=seed['tag']
                    r.pop('pendingSignal',None)
                if r['tag'] in ('Open','Upcoming'):r['checked']=today
            elif r['tag']=='Open':
                r['tag']='Check dates'
                r['pendingSignal']=True
    if review_file.exists():
        for row in json.loads(review_file.read_text(encoding='utf-8')):
            if not verify(row,today) or row['checked']!=today:
                print('Skipped unverified review entry')
                continue
            catalog[row['u']]={**row,'k':3,'auto':False}
    for url,row in catalog.items():
        if row.get('board'):
            if url in board and row['x'] not in failed:
                if row['x']=='HackerRank' and row['tag']=='Open':row['checked']=today
            elif row['tag']=='Open':row['tag']='Check dates'
        row['d']=row.get('d') or ''
        row['tag']=effective(row,today)
    return list({**board,**catalog}.values())
