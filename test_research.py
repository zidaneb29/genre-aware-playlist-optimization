"""Offline checks for the Phase 2A observations and controls."""
from collections import Counter
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
import unittest
from unittest.mock import Mock, patch

from research import pilot, probe


class Diagnostics(unittest.TestCase):
    def test_retry_budget(self):
        request = Mock(return_value=(503, None, b""))
        sleep = Mock()
        rows = probe.check(pilot.MB, request, sleep)
        self.assertEqual([503, 503], [r["status"] for r in rows])
        sleep.assert_called_once_with(5)
        self.assertEqual(request.call_count, 2)

    def test_stop(self):
        for status, retry in [(503, "600"), (429, None), (302, None)]:
            request = Mock(return_value=(status, retry, b""))
            self.assertEqual(len(probe.check(pilot.WD, request, self.fail)), 1)
        row, = probe.check(pilot.MB, Mock(side_effect=TimeoutError()), self.fail)
        self.assertIsNone(row["status"])
        self.assertEqual(row["outcome"], "TimeoutError")

    def test_validation(self):
        for body in (b"[", b"{}", b"null", b"x" * (probe.LIMIT+1)):
            self.assertEqual(probe.validate(pilot.WD, body), "invalid")
        body = json.dumps(dict(id=probe.MB, name="The Beatles")).encode()
        self.assertEqual(probe.validate(pilot.MB, body), "verified")
        self.assertEqual(probe.validate(pilot.MB, body.replace(b"The", b"A")), "conflict")

    def test_absent_vs_invalid(self):
        item = dict(id="Q1", type="item", labels={"en": {"value": "Example"}},
                    lastrevid=1, claims={})
        data = {"entities": {"Q1": item}}
        self.assertEqual(pilot.summarize("wiki", data, "Q1.json")[-1], [])
        del item["claims"]
        with self.assertRaises(KeyError):
            pilot.summarize("wiki", data, "Q1.json")

    def test_pilot_stops(self):
        for status, retry, expected in [(503, "60", 1), (503, None, 2), (429, None, 1)]:
            fetch = Mock(return_value=(status, retry, b""))
            with redirect_stdout(StringIO()):
                pilot.run("artists", fetch, lambda t: self.assertEqual(t, 2))
            self.assertEqual(fetch.call_count, expected)

    def test_stage_caps(self):
        totals = Counter()
        for stage, cap in pilot.LIMITS.items():
            jobs = list(pilot.queries(stage))
            self.assertEqual(len(jobs), cap)
            totals.update(host for _, host, _ in jobs)
        self.assertLessEqual(totals[pilot.WD]+2, 40)
        self.assertLessEqual(totals[pilot.MB]+2, 90)
        with patch.object(pilot, "queries", return_value=[None]*2):
            with self.assertRaises(ValueError):
                pilot.run("links", self.fail, self.fail)


class Manifest(unittest.TestCase):
    def test_freeze(self):
        content = (pilot.ROOT/"smoke.csv").read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(sha256(content).hexdigest(),
                         "dbae17995336f97e0ab2d9c28931adde7849c003a4f7bd89522b4d09b142ae8b")
        keys = [str(i) for i in range(1, 13)]
        for name in ("ids.csv", "results.csv"):
            self.assertEqual([r["key"] for r in pilot.read(name)], keys)
        rows = pilot.read("results.csv")
        self.assertEqual(sum(int(r["p136"] or 0) for r in rows), 46)
        self.assertEqual(sum(r["outcome"] == "validation" for r in rows), 2)

    def test_balance(self):
        seen = set()
        for name, count in [("smoke.csv", 2), ("expanded.csv", 10)]:
            rows = pilot.read(name)
            strata = Counter(r["stratum"] for r in rows)
            self.assertEqual(sorted(strata.values()), [count]*6)
            for row in rows:
                self.assertNotIn(None, row)
                self.assertTrue(all(row.values()))
                self.assertNotIn(row["artist"], seen)
                seen.add(row["artist"])
                self.assertNotEqual(row["recording_a"], row["recording_b"])
        for s in strata:
            self.assertEqual(Counter(r["split"] for r in rows if r["stratum"] == s),
                             {"tune": 5, "hold": 5})

    def test_graph(self):
        graph = json.loads((pilot.ROOT/"graph.json").read_text())
        self.assertEqual(len(graph["aliases"]["step"]), 2)
        self.assertEqual(graph["aliases"]["weave"], ["c"])
        self.assertEqual({b for a,b in graph["subgenre_of"] if a == "c"}, {"a","b"})
        for kind in ("subgenre_of", "fusion_of", "influenced_by"):
            for a,b in graph[kind]:
                self.assertIn(a, graph["nodes"])
                self.assertIn(b, graph["nodes"])
                self.assertEqual(a in "ef", b in "ef")
