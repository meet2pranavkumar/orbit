"""Undergraduate engineering eligibility from employer qualifications, never title alone."""
import html
import datetime as dt
import re

DIRECT = r"\b(?:b[.\s-]*tech|bachelor(?:['’]s)? of technology)\b"
DEGREE = re.compile(DIRECT + r"|\b(?:bachelor(?:s|['’]s)?|undergraduates?|b\.?\s?s\b|b\.e\b|beng|bsc)\b",re.I)
FIELD = re.compile(r"\b(?:engineering|computer sciences?|computer engineering|computer applications|information technology|data science|artificial intelligence|machine learning|mechatronics|cyber ?security|electronics|CSE|ECE|BEng)\b",re.I)
STUDY = re.compile(r"\b(?:pursu(?:ing|it)|enroll?(?:ed|ment)|studying|student[s]?|working toward[s]?|graduating|expected graduation|final[- ]year|penultimate|on track to graduate|undergraduates?)\b",re.I)
EXCLUDE = re.compile(r"\b(?:ph\.?d|doctorate|doctoral|postdoc|postgraduate|mba|master['’]?s?|m\.?tech|m\.s\.)\b",re.I)
BLOCK = re.compile(r"(?:not (?:open to|eligible for)|excluding|cannot accept|do not accept|no) (?:current |any )?(?:undergrad|bachelor|b\.?\s?tech)|(?:undergrad\w*|b\.?\s?tech|bachelor['’]?s?)(?: students?| candidates?)? (?:are )?(?:ineligible|not (?:eligible|accepted))|(?:must (?:be (?:currently )?(?:enrolled in|pursuing)|have|hold)|requires?) (?:a |an )?(?:master|ph\.?d|doctoral|mba|graduate degree)|(?:ph\.?d|master['’]?s?|mba|graduate students?) (?:degree )?(?:only|required)",re.I)

def eligibility(title, body, day=None):
    """Return the basis and a short, verbatim excerpt, or no match."""
    if not re.search(r'\b(?:interns?|internships?|co[- ]op)\b',title,re.I):
        return None
    if EXCLUDE.search(title) and not DEGREE.search(title):
        return None
    text = ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', html.unescape(body or ''))).split())
    if BLOCK.search(text) or re.search(r'(?:enrolled in|pursuing) (?:an? )?(?:premier )?MBA\b',text,re.I):
        return None
    year = int(day[:4]) if day else dt.date.today().year
    for degree in sorted(DEGREE.finditer(text),key=lambda d:not re.fullmatch(DIRECT,d[0],re.I)):
        start,end=degree.span()
        lead=text[max(0,start-85):start]
        lead=re.split(r'[!?;•]|[.] +(?=[A-Z])',lead)[-1]
        tail=text[end:end+310]
        explicit=bool(re.fullmatch(DIRECT,degree[0],re.I))
        near=re.split(r'[!?;•]|(?<!\b[MSDE])[.] +(?=[A-Z])| - ',tail.lstrip('.'))[0]
        if not explicit and not FIELD.search(degree[0]+near[:120]):
            continue
        if re.search(r'previously earned|already completed|must have completed|graduated with|not pursuing',lead,re.I):
            continue
        if re.search(r'\b(?:finance|economics|business|accounting|marketing|law)\b',near[:65],re.I) and not FIELD.search(near[:65]):
            continue
        # Do not tie an earlier MBA or unrelated qualification to the bachelor's degree.
        enroll=re.search(r'\b(?:currently )?(?:pursu(?:ing|it)|enroll?(?:ed|ment)|studying|working toward[s]?|on track to graduate|final[- ]year|penultimate)\b[^:;]{0,55}$',lead,re.I)
        cohort=re.search(r'\b(20\d\d) graduates? of (?:circuital|engineering)',tail,re.I)
        future=cohort and int(cohort[1])>=year
        if not (enroll or re.search(r'\b(?:students?|undergraduates?|graduating)\b',degree[0]+near[:62],re.I)
                or future or (explicit and STUDY.search(lead+tail[:235]))):
            continue
        prefix=lead[enroll.start():] if enroll else ''
        if explicit and 'graduation year' in lead.lower():
            prefix=lead[lead.lower().index('graduation year'):]
        excerpt=prefix+degree[0]+tail[:300 if future else 230 if explicit else 160]
        if len(tail)>160:excerpt=excerpt.rsplit(' ',1)[0]+'…'
        return dict(btech='explicit' if explicit else 'related',eligibility=excerpt.strip())
    return None
