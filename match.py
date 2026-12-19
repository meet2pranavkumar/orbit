"""Read skills from role-specific content. Store names only, never job bodies."""
import html
import re
from pathlib import Path

PATHS = {}
PATTERNS = {}
aliases = {
    'Go':r'(?-i:Go)(?=\s*[,/)]|\s+programming)',
    'C++':r'cpp', 'HTML':r'html5', 'CSS':r'css3',
    'Data structures & algorithms':r'algorithms?|DSA',
    'Object-oriented design':'OOP', 'Git':r'version control',
    'React':r'react native', 'Computer networks':r'network protocols|TCP/IP',
    'Databases':r'database management|relational databases?|DBMS|RDBMS',
    'Cybersecurity':r'information security|application security|security engineering',
    'Kubernetes':'k8s', 'AWS':'amazon web services', 'Google Cloud':'google cloud',
    'Machine learning':'ML', 'Language models':'LLMs?', 'NLP':'NLP',
    'Generative AI':'GenAI', 'Reinforcement learning':'RLHF',
    'Data analysis':r'data analytics|analy[sz](?:e|ing) data',
    'Statistics':'statistical (?:modeling|analysis|methods|inference)',
    'Linear algebra':r'matrix algebra', 'Excel':r'spreadsheets?',
    'Electronics':r'electronics|PCB|electrical engineering',
    'Embedded systems':'embedded software|firmware', 'FPGA':'verilog|VHDL',
    'CAD':'SolidWorks|AutoCAD', 'UX design':r'user research|user experience design|product design|UI/UX',
    'Communication':r'(?:written|oral|verbal|interpersonal|strong|effective|clear) communication|internal communications|write and speak clearly|communicate (?:effectively|clearly)',
    'Finance':r'financial (?:models?|planning)|corporate finance',
    'Recruiting':r'talent acquisition|sourcing candidates',
    'AI':r'AI tools|AI systems',
    'Product management':r'product manager',
    'Marketing':r'digital marketing|social media(?: marketing| manager| intern| strategies)|marketing campaigns?',
    'Sales':r'sales development|lead generation|sales pipeline',
    'Game development':r'level design|game design',
    'APIs':r'API development|API design|RESTful|REST APIs?',
}
for line in Path('content/skills.txt').read_text(encoding='utf-8').splitlines():
    if not line or line.startswith('#'):
        continue
    name, rest = line.split('|',1)
    term, first, second, exercise = rest.rsplit('|',3)
    if name in aliases:
        term += '|' + aliases[name]
    PATHS[name] = dict(start=first, apply=second, task=exercise)
    PATTERNS[name] = re.compile(r'(?<![\w+#])(?:'+term+r')(?![\w+#])',re.I)

def clean(text):
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ',html.unescape(text or ''))).split())

def scope(text):
    # Avoid common company descriptions, benefits and legal text.
    text = html.unescape(text or '')
    text = re.sub(r'<div class="content-(?:intro|conclusion)">.*?</div>', ' ',text,flags=re.I|re.S)
    text = clean(text)
    if text.startswith('Tower Research Capital is a leading'):
        text = text.split('highly intelligent and motivated colleagues',1)[-1]
    text = re.sub(r'(?i)spark (?:innovation|creativity|new ideas)|U\.S\.C\.|C-CURE|C-suite|C-level', ' ', text)
    if text.startswith('Basic qualifications:'):
        return text[:12000]
    if re.search(r'what we offer.*what we are looking for',text,re.I):
        text = re.split('what we are looking for',text,flags=re.I)[-1]
    start = re.search(r"\b(?:your (?:impact|role:|responsibilities|work)|what (?:you(?:.ll| will) (?:do|work|be doing)|we (?:look for|need from you|are looking for))|the impact you will have|in this role|as an? [^.!?]{1,52}intern\b|key responsibilities|responsibilities:|minimum qualifications|qualifications:|about the role|you will:|you.ll:|requirements:)",text,re.I)
    if start and start.start() < len(text)*0.77:
        text=text[start.start():]
    text = re.split(r'\b(?:equal (?:employment )?opportunity|compensation and benefits|benefits and perks|our benefits|pay transparency|about (?:databricks|stripe|the company)|how we hire|applicant privacy|pay range|salary range|what we offer|what you.ll find at MongoDB|about MongoDB|our inclusive culture|our mission and products)\b',text,flags=re.I)[0]
    return text[:13000]

LANGUAGES=set('C C++ C# Python Java JavaScript TypeScript Scala Perl Ruby Go Rust Kotlin Swift R'.split())
def skills(title,text,company=''):
    text = title+' . '+scope(text)
    hiring=bool(re.search(r'\b(?:HR|human resources|recruitment|talent acquisition|people partner|people operations|recruiter|recruiting)\b',title,re.I)) and 'University Talent Acquisition' not in title
    terms={}
    for name,regex in PATTERNS.items():
        if name=='Recruiting' and not hiring: continue
        if name==company and not re.search(r'(?:experience (?:with|using)|using|proficiency in) '+re.escape(name)+r'\b',text,re.I):
            continue
        for m in regex.finditer(text):
            if name=='C' and re.match(r"['’]\w",text[m.end():]):continue
            if name=='CAD' and (re.match(r'\s*[$0-9]',text[m.end():]) or re.search(r'\d\s*$',text[:m.start()])):continue
            if name=='Excel' and m[0].lower()=='excel' and re.search(r'(?:to|you|they|can|will|who)\s+$',text[:m.start()],re.I):
                continue
            if name=='Excel' and re.match(r' (?:in|at|as|with|by|within|when)\b',text[m.end():],re.I):
                continue
            if name=='React' and re.match(r' (?:to|quickly|with)\b',text[m.end():],re.I):
                continue
            if name=='R' and re.match(r'\s*(&|and |/|-)D\b',text[m.end():],re.I):
                continue
            if name=='C' and re.match(r'\s*[- ](?:suite|level|round|funding|series|corp)',text[m.end():],re.I):
                continue
            if name=='C' and re.search(r'(series|vitamin|class)\s+$',text[:m.start()],re.I):
                continue
            terms[name]=m.span()
            break
    names=sorted(terms,key=terms.get)
    # Group explicit programming-language alternatives. Other mentions stay independent.
    groups=[]
    for name in names:
        prev=groups[-1][-1] if groups else ''
        if name in LANGUAGES and prev in LANGUAGES and re.fullmatch(r'\s*(?:,|/|,?\s*or)\s*',text[terms[prev][1]:terms[name][0]],re.I):
            groups[-1].append(name)
        else:
            groups.append([name])
    alternatives=[]
    for group in groups:
        if len(group)<2:continue
        a,b=terms[group[0]][0],terms[group[-1]][1]
        if re.search(r'\bor\b',text[a:b],re.I) or re.search(r'(?:such as|one of|one systems language|one programming language|e\.g\.|for example|like)\s*[:,(]?\s*$',text[max(0,a-30):a],re.I):
            alternatives.append(group)
    return names,alternatives
