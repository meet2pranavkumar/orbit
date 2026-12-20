import unittest,json,pathlib
from match import skills,PATHS
from refresh import INTERN

class SkillTests(unittest.TestCase):
    def test_keywords(self):
        self.assertEqual(skills('Intern','C++, JavaScript and SQL')[0],['C++','JavaScript','SQL'])
        self.assertEqual(skills('Intern','To excel quickly. CAD $47 hourly. U.S.C. 14. Recruiting policy.')[0],[])
        self.assertEqual(skills('Intern','What you will do: use Python. About MongoDB: AWS and Azure.')[0],['Python'])
    def test_header_order(self):
        self.assertEqual(skills('Intern','What we offer: training. What we are looking for: Python and SQL')[0],['Python','SQL'])
        self.assertEqual(skills('Intern','What you will do: Java. What we offer: AI tools.')[0],['Java'])
    def test_or(self):
        self.assertEqual(skills('Intern','C/C++, Python, Java or Perl')[1],[['C','C++','Python','Java','Perl']])
        self.assertEqual(skills('Intern','Java and Python')[1],[])
    def test_title(self):
        self.assertFalse(INTERN.search('International operations and internal controls'))
        self.assertTrue(INTERN.search('SDE I Intern'))
    def test_courses(self):
        d=json.loads(pathlib.Path('public/feed.json').read_text(encoding='utf-8'))
        ids={r.get('id') for r in d['items'] if r['k']==1}
        self.assertTrue(all(p['start'] in ids and p['apply'] in ids for p in PATHS.values()))
        self.assertEqual(len(set(r['u'] for r in d['items'])),len(d['items']))
        self.assertEqual(d['paths'],PATHS)
        self.assertTrue(all(r['u'].startswith('https://') for r in d['items']))


class OpportunityTests(unittest.TestCase):
    def test_data(self):
        import ambassadors
        data=json.loads(pathlib.Path('public/feed.json').read_text(encoding='utf-8'))
        roles=[i for i in data['items'] if i['k']==3]
        self.assertEqual(data['version'],3)
        self.assertTrue(roles)
        self.assertTrue(all(ambassadors.verify(r,data['date']) for r in roles))
        self.assertTrue(any(r['india'] for r in roles))
        certificates=[i for i in data['items'] if i['tag']=='Free certificate']
        self.assertTrue(all(r['certificate'] for r in certificates))
        self.assertTrue(any(r.get('ai') for r in certificates))
        self.assertTrue(any(not r.get('ai') for r in certificates))

    def test_company_courses_survive_refresh(self):
        import refresh
        from unittest.mock import patch
        from contextlib import redirect_stdout
        import io
        data=json.loads(pathlib.Path('public/feed.json').read_text(encoding='utf-8'))
        expected=list(refresh.curated_courses())
        self.assertEqual(len({r['u'] for r in expected}),len(expected))
        self.assertEqual(len({r['id'] for r in expected}),len(expected))
        self.assertTrue(all(r.get('certificate') for r in expected if r['tag']=='Free certificate'))
        # Simulate an older snapshot and a temporary SkillUp outage. No external requests.
        old={'items':[r for r in data['items'] if not r.get('curated')]}
        def replay(name,day):
            return [r for r in old['items'] if r['x']==name and r['k']!=3]
        with patch.object(refresh,'harvest',side_effect=replay), \
             patch.object(refresh,'download',side_effect=OSError('offline')), \
             redirect_stdout(io.StringIO()):
            updated=refresh.refresh(old)
        for feed in (data,updated):
            rows={r['u']:r for r in feed['items']}
            self.assertEqual(len(rows),len(feed['items']))
            for row in expected:
                self.assertEqual({field: rows[row['u']][field] for field in row},row)
            self.assertTrue(any(r['x']=='Simplilearn' for r in rows.values()))
        self.assertIn('Simplilearn',updated['failed'])

    def test_titles(self):
        from ambassadors import student_role
        for title in ('Campus Crew Ambassador','University Brand Ambassador','Campus Lead','Student Partner','Student AI Ambassador'):
            self.assertTrue(student_role(title))
        for title in ('University Recruiter','Brand ambassador','Software Engineering Intern','Director of Student Ambassadors','Student Ambassador Program Manager'):
            self.assertFalse(student_role(title))

    def test_update(self):
        import ambassadors,tempfile
        day='2026-12-18'
        role=json.loads(pathlib.Path('content/ambassadors.json').read_text(encoding='utf-8'))[0]
        new=dict(role,u='https://example.org/role',t='Student partner',checked=day)
        self.assertFalse(ambassadors.verify(dict(new,u='http://example.org/role'),day))
        self.assertFalse(ambassadors.verify(dict(new,requirements=''),day))
        self.assertEqual(ambassadors.effective(new,'2026-12-26'),'Check dates')
        self.assertEqual(ambassadors.effective(new,'2027-01-01'),'Closed')
        with tempfile.TemporaryDirectory() as td:
            review=pathlib.Path(td)/'review.json'
            review.write_text(json.dumps([new,dict(new,u='file:///foo')]))
            saved=ambassadors.programs({'items':[]},{},[],day,lambda url:b'',review)
            self.assertEqual(sum(r['u']==new['u'] for r in saved),1)
            self.assertNotIn('file:///foo',[r['u'] for r in saved])
            review.unlink()
            next_day=ambassadors.programs({'items':saved},{},[],'2026-12-19',lambda url:b'',review)
            self.assertTrue(any(r['u']==new['u'] for r in next_day))

    def test_certificate_evidence(self):
        import certificates as c
        url='ai-lab-skillup'
        body=('<link rel="canonical" href="'+c.ROOT+url+'"><h1>AI Lab</h1><div>This Course Includes Free Course 5 Hours Of self-paced learning Completion Certificate</div>').encode()
        self.assertIsNone(c.parse(url,body,'2026-12-18'))
        row=c.parse(url,body+b' Free completion certificate','2026-12-18')
        self.assertTrue(row['ai'])
        self.assertEqual(row['tag'],'Free certificate')
        self.assertEqual(row['l'],'5 hr')
