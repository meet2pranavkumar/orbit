import unittest
from btech import eligibility
import refresh
from pathlib import Path


class DegreeTests(unittest.TestCase):
    def test_explicit(self):
        for degree in ['B.Tech', 'BTech', 'B Tech', 'Bachelor of Technology']:
            match = eligibility('Data Center Intern', f'Currently enrolled in {degree} in IT')
            self.assertEqual(match['btech'],'explicit')
            self.assertIn(degree,match['eligibility'])

    def test_related(self):
        for degree in ["pursuing a bachelor’s or master’s in computer science",
                       "enrolled in a B.S. in Electrical Engineering",
                       "Undergraduate students in mechanical engineering"]:
            self.assertEqual(eligibility('Software Intern',degree)['btech'],'related')

    def test_exclusions(self):
        for body in ['B.Tech graduates only', 'Currently pursuing an MBA. Previous B.Tech required.',
                     'PhD in Computer Science required', 'No B.Tech students eligible',
                     'Currently pursuing a bachelor’s degree in Accounting',
                     'Any degree', 'Experience in software engineering', '']:
            self.assertIsNone(eligibility('Engineering Intern',body),body)
        self.assertIsNone(eligibility('PhD Intern','Bachelor’s student in computer science'))
        self.assertIsNone(eligibility('HR Trainee','B.Tech students'))

    def test_bundled_data(self):
        feed=refresh.read_feed(Path('public/feed.json'))
        jobs=[r for r in feed['items'] if r['k']==0]
        self.assertTrue(jobs)
        self.assertTrue(all(r['btech'] in ('explicit','related') and r['eligibility'] for r in jobs))
        jobs[0].pop('btech')
        with self.assertRaises(ValueError):
            refresh.validate(feed)
