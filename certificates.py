"""Free learning catalogue updates using publisher-provided course metadata."""
import html
import json
import re
from pathlib import Path
from xml.etree import ElementTree
import datetime as dt

ROOT='https://www.simplilearn.com/'
INDEX=ROOT+'sitemaps/sitemap_skillup.xml'
PROOF=ROOT+'skillup-free-online-courses'
AI=re.compile(r'(?<![a-z])(?:ai|genai|ml|rag|llm|nlp|neural[- ]networks?|deep[- ]learning|machine[- ]learning|artificial[- ]intelligence|natural[- ]language|computer[- ]vision|opencv|pytorch|tensorflow|sagemaker|copilot|gemini|prompt[- ]engineering|langchain|hugging[- ]face|chatgpt|claude|yuvai|sora|n8n|tabnine)(?![a-z])',re.I)
# Alternative landing pages for the same or closely overlapping lessons.
SKIP={'introduction-to-generative-ai-models-free-course-skillup','introduction-to-generative-ai-fundamentals-skillup','free-rag-course-for-beginners-skillup','free-rag-for-beginners-course-skillup','generative-ai-for-beginners-free-course-skillup','free-machine-learning-beginners-course-skillup','generative-ai-fundamentals-course-skillup'}
def clean(s):
    return ' '.join(html.unescape(re.sub('<[^>]+>', ' ',s)).split())
def parse(slug,body,day):
    if slug in SKIP or not re.fullmatch('[a-z0-9-]+-skillup',slug):return None
    s=body.decode('utf8','replace')
    title=re.search('<h1[^>]*>(.*?)</h1>',s,re.I|re.S)
    canonical=re.search('rel="canonical" href="([^"]+)"',s)
    if not title or not canonical or canonical[1]!=ROOT+slug:return None
    txt=clean(re.sub(r'<(script|style)[^>]*>.*?</\1>',' ',s,flags=re.I|re.S))
    details=txt.partition('This Course Includes')[2][:260]
    if 'Completion Certificate' not in details or 'Free Course' not in details:return None
    if not re.search(r'free (?:completion )?certificate|certificate (?:for free|at no cost)',txt,re.I):return None
    title=clean(title[1]).split('|')[0].strip()
    title=re.sub(r'(?i)^free +| (?:free )?course (?:online )?with certifi(?:cate|cation)(?: online)?$|(?: -)? (?:free )?course(?: online)?$|(?: -)? free(?: online)?$|: (?:enroll now!?|master aws|dive into ai with no cost|unleash ai potential|unlock your data potential|enhance your coding skills|master advanced ai techniques|dive into cloud capabilities|unlock data analysis skills|master modern deployment|enroll to master aws)$','',title).strip(' -')
    title=title.replace('Course:',' –').replace('Course -','–').replace('Course –','–').replace('Free Certification','').replace('Learn Opencv','OpenCV').strip()
    title=' '.join(title.split())
    title=re.sub(r"(?i)^course (?:on |to learn )|(?: course)?(?: free)? with certifi(?:cate|cation)(?: 2026)?| free online$| (?:course|program)(?= for beginners)| course(?: online)?$|: learn the basics for$|: & expert guidance$| & certification – start today$| online$","",title).strip()
    title=re.sub(r"^Learn PostgreSQL$","PostgreSQL",title).replace("Tensorflow","TensorFlow").replace("AI ML Projects","AI and ML Projects").replace("GIT","Git").replace(' Course','').replace(' For Beginners',' for Beginners')
    title=title.strip(' –-:|')
    title={'Tabnine':'AI for Coding with Tabnine','n8n':'Build AI Agents with n8n','DSA':'Data Structures and Algorithms'}.get(title,title)
    if not title or len(title)>135:return None
    dur=re.search(r'(\d+(?:\.\d+)?)\s+(Hours?|Minutes?)\s+Of self-paced',details,re.I)
    days=re.search(r'(\d+) Days of Access',details)
    duration=(dur[1]+(' hr' if dur[2].lower().startswith('hour') else ' min')) if dur else 'Self-paced'
    label=duration+(' · '+days[1]+' days of access' if days else '')
    return dict(x='Simplilearn',u=ROOT+slug,t=title,k=1,id='skillup-'+slug[:-8],l=label,d='',tag='Free certificate',ai=bool(AI.search(slug+' '+title)),curated=True,checked=day,info=PROOF,certificate='Register for the free SkillUp course and complete its required lessons and assessments within the access period. Download the completion certificate from your account.')
def update(old,day,download):
    seed=json.loads(Path('content/skillup.json').read_text(encoding='utf-8'))
    previous={}
    for item in old['items']:
        if item.get('x')=='Simplilearn' and item.get('curated') and item['u'].startswith(ROOT):
            previous[item['u']]=item
    if not previous:
        previous={i['u']:i for i in seed}
    try:
        urls=[el.text for el in ElementTree.fromstring(download(INDEX)).findall('{*}url/{*}loc') if el.text]
        if len(urls)<80:raise ValueError('Incomplete course index')
    except Exception:
        return list(previous.values()),False
    approved={u:r for u,r in previous.items() if u in urls}
    # Rotate across both AI and general courses without fetching the entire catalogue.
    candidates=[u for u in reversed(urls) if u.startswith(ROOT) and u not in previous
                and u[len(ROOT):] not in SKIP and re.fullmatch('[a-z0-9-]+-skillup',u[len(ROOT):])]
    def rotate(group,size):
        if not group:return []
        i=(dt.date.fromisoformat(day).toordinal()*size)%len(group)
        return (group[i:]+group[:i])[:size]
    new=rotate([u for u in candidates if AI.search(u)],3)+rotate([u for u in candidates if not AI.search(u)],2)
    aged=sorted(approved,key=lambda u:approved[u].get('checked',''))
    for url in new+[u for u in aged if approved[u].get('checked')!=day][:5]:
        slug=url[len(ROOT):]
        if not re.fullmatch('[a-z0-9-]+-skillup',slug):continue
        try:
            body=download(url)
            row=parse(slug,body,day)
            if row:approved[url]=row
            elif b'This Course Includes' in body:approved.pop(url,None)
        except Exception:continue
    result={}
    for row in approved.values():
        result.setdefault(row['t'].casefold(),row)
    return (list(result.values()),True) if result else (list(previous.values()),False)
