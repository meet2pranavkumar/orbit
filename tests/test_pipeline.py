"""Use real source rows from the packaged catalog for reconciliation tests."""

from copy import deepcopy
import datetime as dt, json, unittest
from unittest.mock import patch
from pathlib import Path
import discovery, refresh, pipeline as p, transport


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = refresh.read_feed(p.FEED)
        cls.day = cls.data["date"]
        cls.now = dt.datetime.fromisoformat(cls.day + "T08:00:00+05:30")

    def test_real_duplicate_and_update(self):
        source = deepcopy(self.data)
        job = next(r for r in source["items"] if r["k"] == 0)
        more = deepcopy(job)
        more["u"] += ("&" if "?" in more["u"] else "?") + "utm_source=orbit"
        self.assertEqual(p.identity(more), p.identity(job))
        job["description"] = job["t"]
        report = p.report_for(self.day)
        state = p.initial()
        result = p.reconcile(self.data, source, [more], state, report, self.now)
        self.assertGreaterEqual(report["duplicates"], 1)
        self.assertEqual(report["new_internships"], 0)
        self.assertEqual(next(r for r in result["items"] if r["u"] == job["u"])["description"], job["t"])
        again = p.report_for(self.day)
        p.reconcile(result, deepcopy(result), [], state, again, self.now)
        self.assertEqual(again["new_courses"], 0)
        self.assertEqual(again["new_companies"], [])

    def test_real_deadlines(self):
        seed = json.loads(Path("content/ambassadors.json").read_text())
        exact = next(r for r in seed if r.get("until"))
        end = dt.datetime.fromisoformat(exact["until"])
        self.assertFalse(p.expired(exact, end - dt.timedelta(seconds=2)))
        self.assertTrue(p.expired(exact, end + dt.timedelta(seconds=2)))
        past = next(r for r in seed if r.get("deadline") and r["deadline"] < self.day)
        state = p.initial()
        row = dict(past, k=3)
        result = p.reconcile(
            self.data, deepcopy(self.data), [row], state, p.report_for(self.day), self.now
        )
        self.assertIn(p.identity(row), state["archive"])
        self.assertNotIn(row["u"], [r["u"] for r in result["items"]])

    def test_fail_closed(self):
        with patch("refresh.read_feed", return_value=self.data), patch(
            "pipeline.STATE", Path("orbit-data/state.json")
        ), patch("pipeline.write") as write, patch("search.web"), patch("search.boards"), patch(
            "structured.collect", return_value=[]
        ), patch(
            "discovery.repos", return_value=[]
        ), patch(
            "discovery.carpentries", return_value=[]
        ), patch(
            "refresh.refresh", side_effect=refresh.CoverageError("offline")
        ), patch(
            "refresh.save_snapshot"
        ) as save, patch.dict(
            "os.environ", {"GITHUB_EVENT_NAME": "schedule"}
        ), patch(
            "builtins.print"
        ):
            with self.assertRaises(refresh.CoverageError):
                p.run()
            save.assert_not_called()
            self.assertEqual(write.call_args.args[1]["status"], "failed")

    def test_misleading_urls(self):
        for u in [
            "https://bit.ly/link",
            "https://127.0.0.1/x",
            "https://github.com@other.com/x",
            "http://github.com/x",
        ]:
            self.assertFalse(discovery.public(u))
        with self.assertRaises(ValueError):
            transport.host("https://api.github.com.evil.com/")

    def test_rotating(self):
        q = list(discovery.queries(self.day))
        self.assertNotEqual(
            q, list(discovery.queries((self.now.date() + dt.timedelta(days=1)).isoformat()))
        )
        self.assertTrue(any(self.day[:4] in v for v in q))

    def test_fuzzy(self):
        r = next(r for r in self.data["items"] if r["k"] == 1 and len(r["t"]) > 40)
        self.assertTrue(p.similar(r, dict(r, t=r["t"] + "s")))
        self.assertFalse(p.similar(r, dict(r, t=r["t"] + " 2")))
