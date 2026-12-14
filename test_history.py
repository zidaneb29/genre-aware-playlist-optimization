import bz2
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from datetime import datetime, timezone

from research import history as h
from research import ledger, measure

R, G, H = [str(i)*8+"-0000-0000-0000-000000000000" for i in range(3)]
ROW = f"{R}\t{G}\tx\tx---y\tx\t\n"


class Historical(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        h.setup(self.db)
        folder = tempfile.TemporaryDirectory(dir="research")
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/"synthetic.bz2"

    def load(self, data, source="a", split="train", **kwargs):
        self.path.write_bytes(bz2.compress(b"recordingmbid\treleasegroupmbid\tgenre1\n"+data))
        return h.ingest(self.db, self.path, source, split, "fixture", **kwargs)

    def test_provenance(self):
        stats = self.load((ROW+ROW.replace(G,H)).encode())
        self.assertEqual(stats["repeated_labels"], 2)
        self.load(ROW.encode(), split="validation")
        self.load(ROW.encode(), source="b")
        rows = h.lookup(self.db, R)
        self.assertEqual([r[5] for r in rows], [G,H,G,G])
        self.assertEqual(rows[0][:5], ("a","train","2553414-v1","CC BY-NC-SA 4.0",2))
        self.assertEqual(json.loads(rows[0][-1]), ["x","x---y","x"])
        self.assertEqual(h.lookup(self.db, H), [])
        self.assertEqual(rows, h.lookup(self.db,R))

    def test_bad(self):
        stats = self.load(b"bad\n\xff\n"+b"x"*70000+b"\n"+ROW.encode())
        self.assertEqual(stats["invalid"], {"width":1,"encoding":1,"long_line":1})
        self.assertEqual(stats["valid"], 1)
        self.assertEqual(h.parse(ROW.replace(G,"").encode()),"group")
        self.assertEqual(h.parse(ROW.replace(R,"bad").encode()),"recording")
        self.assertEqual(h.parse(ROW.replace("x---y","x---").encode()),"label")
        self.assertEqual(h.parse(ROW.replace("x---y","a"*513).encode()),"label")

    def test_bound(self):
        with self.assertRaises(ValueError):
            self.load(ROW.encode(), ceiling=50)
        self.assertEqual(self.db.execute("SELECT count(*) FROM source").fetchone()[0],0)

    def test_denominators(self):
        targets = [dict(key=str(i),identity=s) for i,s in enumerate(
            ["wd_provisional","wd_provisional","plausible","conflict","unresolved"])]
        hits = {"0","2","3"}
        self.assertEqual(measure.coverage(targets, hits, "wd_provisional"), (1,2,5))
        self.assertEqual(measure.coverage(targets[2:], set(), "wd_provisional"), (0,0,3))
        self.assertEqual(measure.coverage(targets, hits, "independently_confirmed"), (0,0,5))
        targets.append(dict(key="5",identity="independently_confirmed"))
        self.assertEqual(measure.coverage(targets, hits | {"5"}, "independently_confirmed"), (1,1,6))

    def test_header_only_budget(self):
        size = len(b"recordingmbid\treleasegroupmbid\tgenre1\n")
        with self.assertRaisesRegex(ValueError, "expansion limit"):
            self.load(b"", ceiling=size-1)
        self.assertEqual(self.load(b"", ceiling=size)["bytes"], size)

    def test_final_crosswalk(self):
        targets = measure.load_targets()
        self.assertEqual(len(targets), 24)
        self.assertEqual({r["key"] for r in targets if r["identity"] == "wd_provisional"},
                         {"2a","5a","9a","9b","11a"})
        self.assertFalse(any(r["identity"] == "independently_confirmed" for r in targets))
        self.assertEqual(measure.join_targets(targets, targets[::-1]), targets)

    def test_invalid_crosswalk(self):
        targets = measure.load_targets()
        for bad in (targets[:-1], targets[:-1]+targets[:1],
                    [dict(targets[0],identity="independently_confirmed")]+targets[1:]):
            with self.assertRaises(ValueError):
                measure.join_targets(targets, bad)
        with self.assertRaises(ValueError):
            measure.join_targets([dict(r,candidate_mbid="") for r in targets], targets)

    def test_repeatable(self):
        self.load(ROW.encode())
        expected = h.lookup(self.db, R)
        with sqlite3.connect(":memory:") as db:
            h.setup(db)
            h.ingest(db, self.path, "a", "train", "fixture")
            self.assertEqual(h.lookup(db, R), expected)
        db.close()


class Durable(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir="research")
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name)/"state.json"
        ledger.save(self.file, {"attempts": [], "stops": {}})

    def run_fake(self, transport):
        ledger.attempt("www.wikidata.org", "/test", transport, self.file, lambda _: None)

    def test_dates(self):
        start = datetime(2026,12,13,tzinfo=timezone.utc)
        for raw in ("60","Sun, 13 Dec 2026 00:01:00 GMT"):
            self.assertEqual(ledger.cooldown(raw,start),"2026-12-13T00:01:00+00:00")
        for raw in ("-1","", "1, 3", "0.5", "9"*80, "Sun, 13 Dec 2026 00:01:00"):
            self.assertIsNone(ledger.cooldown(raw,start))

    def test_header(self):
        self.run_fake(lambda *_: (503,"60, 120",b""))
        state = json.loads(self.file.read_text())
        row, = state["attempts"]
        self.assertEqual(row["retry_after"],"60, 120")
        self.assertIsNone(row["retry_at"])
        self.assertTrue(row["observed"])
        self.assertIn("wd",state["stops"])

    def test_interrupted(self):
        def interrupt(*args):
            self.assertEqual(json.loads(self.file.read_text())["attempts"][0]["outcome"],"reserved")
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.run_fake(interrupt)
        self.assertEqual(json.loads(self.file.read_text())["attempts"][0]["outcome"],"KeyboardInterrupt")

    def test_replace_failure(self):
        with patch.object(ledger.os,"replace",side_effect=OSError), self.assertRaises(OSError):
            self.run_fake(self.fail)
        self.assertEqual(json.loads(self.file.read_text())["attempts"],[])
        self.assertTrue(self.file.with_suffix(".lock").exists())
