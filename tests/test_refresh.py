"""Exercise recovery paths without sending requests to providers."""
import copy
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import ambassadors
import certificates
import refresh


class RefreshTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path('public/feed.json')
        cls.data = refresh.read_feed(cls.source)

    def test_widespread_failure_stops_before_publication(self):
        with patch.object(refresh, 'harvest', side_effect=OSError('unavailable')), \
             patch.object(refresh, 'download', side_effect=AssertionError('unexpected request')), \
             redirect_stdout(io.StringIO()), self.assertRaises(refresh.CoverageError):
            refresh.refresh(self.data)

    def test_unavailable_board_is_retained_and_removed_listing_is_dropped(self):
        # Use synthetic postings on two configured boards to avoid relying on live vacancy counts.
        sample = next(r for r in self.data['items'] if r['k'] == 0)
        failed, removed, active = refresh.companies[:3]
        keep = dict(sample, x=failed, u='https://example.org/keep')
        drop = dict(sample, x=removed, u='https://example.org/expired')
        new = dict(sample, x=active, u='https://example.org/new')
        old = dict(self.data, items=[r for r in self.data['items'] if r['k'] != 0] + [keep,drop])

        def board(name, day):
            if name == failed:
                raise OSError('timeout')
            if name == active:
                return [new]
            return [r for r in old['items'] if r['x']==name and r['k'] in (1,2) and not r.get('curated')]

        with patch.object(refresh, 'harvest', side_effect=board), \
             patch.object(refresh, 'download', side_effect=OSError('offline')), \
             redirect_stdout(io.StringIO()):
            refreshed = refresh.validate(refresh.refresh(old))
        urls = {r['u'] for r in refreshed['items']}
        self.assertIn(keep['u'], urls)
        self.assertIn(new['u'], urls)
        self.assertNotIn(drop['u'], urls)
        self.assertIn(failed, refreshed['failed'])
        self.assertIn(removed, refreshed['ok'])

    def test_cache_reuse_and_corruption(self):
        with tempfile.TemporaryDirectory() as directory:
            cache = Path(directory) / 'cache.json'
            with redirect_stdout(io.StringIO()):
                self.assertEqual(refresh.previous_snapshot(self.source, cache), self.data)
                refresh.save_snapshot(cache, dict(self.data, failed=['Demo']))
                self.assertEqual(refresh.previous_snapshot(self.source, cache)['failed'], ['Demo'])
                cache.write_text('{broken', encoding='utf-8')
                self.assertEqual(refresh.previous_snapshot(self.source, cache), self.data)

    def test_invalid_update_cannot_replace_previous_feed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'feed.json'
            refresh.save_snapshot(path, self.data)
            original = path.read_bytes()
            for change in ({'u':'http://example.org/post'}, {'info':'javascript:alert(1)'},
                           {'certificate':''}, {'exam':'true'}, {'topics':42}):
                bad = copy.deepcopy(self.data)
                next(r for r in bad['items'] if r['tag']=='Free certificate').update(change)
                with self.assertRaises(ValueError):
                    refresh.save_snapshot(path, bad)
                self.assertEqual(path.read_bytes(), original)

    def test_cache_keeps_a_removed_course_out_during_an_outage(self):
        rows = [r for r in self.data['items'] if r['x']=='Simplilearn']
        self.assertTrue(rows)
        def unavailable(url):
            raise OSError('offline')
        sample = [rows[-1]]
        restored, success = certificates.update({'items':sample}, self.data['date'], unavailable)
        self.assertFalse(success)
        self.assertEqual(restored, sample)

    def test_successful_program_recheck_after_temporary_failure(self):
        programs = json.loads(Path('content/ambassadors.json').read_text(encoding='utf-8'))
        item = next(r for r in programs if r['x']=='AWS')
        def run(rows, day, response):
            results = ambassadors.programs({'items':rows}, {}, [], day, lambda url:response)
            return next(r for r in results if r['u']==item['u'])
        valid = ' '.join(ambassadors.SIGNALS[item['x']]).encode()
        checked = run([item], '2026-12-19', valid)
        self.assertEqual(checked['tag'], 'Open')
        missing = run([checked], '2026-12-20', b'')
        self.assertEqual(missing['tag'], 'Check dates')
        self.assertEqual(missing['checked'], '2026-12-19')
        recovered = run([missing], '2026-12-21', valid)
        self.assertEqual(recovered['tag'], 'Open')
        self.assertEqual(recovered['checked'], '2026-12-21')
        self.assertEqual(run([recovered], '2027-01-26', valid)['tag'], 'Closed')
