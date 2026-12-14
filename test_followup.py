"""Synthetic field validation, ledger and frozen crosswalk regressions."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from research import claims, context, ledger, pilot, probe


def statement(kind="value", rank="normal"):
    snak = dict(property="P136", snaktype=kind)
    if kind == "value":
        snak["datavalue"] = {"type": "wikibase-entityid",
                             "value": {"id": "Q2", "entity-type": "item"}}
    return dict(type="statement", rank=rank, mainsnak=snak, references=[{"snaks": {}}])


class Fields(unittest.TestCase):
    def setUp(self):
        self.item = dict(id="Q1", type="item", claims={"P136": []})
        self.notes = []

    def parse(self):
        return pilot.summarize("inspect", {"entities": {"Q1": self.item}}, "Q1.json", self.notes)

    def test_optional(self):
        self.assertEqual(self.parse(), [None, None, [], []])
        self.assertIn("labels.en absent", self.notes)
        self.assertIn("descriptions.en absent", self.notes)

    def test_rank_and_snak(self):
        self.item["claims"]["P136"] = [statement("novalue"), statement("somevalue"),
                                       statement(rank="deprecated"), statement(rank="preferred")]
        self.assertEqual(self.parse()[-1], [["Q2", "preferred", 1]])
        for kind in ("novalue", "somevalue", "deprecated"):
            self.assertTrue(any(note.endswith(kind) for note in self.notes))

    def test_invalid_identity(self):
        for key, value in [("id", "Q2"), ("type", "property")]:
            with patch.dict(self.item, {key: value}), self.assertRaisesRegex(ValueError, "entity."+key):
                self.parse()

    def test_invalid_id(self):
        for value in (None, "Q0", "P136", "Q01", 1):
            row = statement()
            row["mainsnak"]["datavalue"]["value"]["id"] = value
            self.item["claims"]["P136"] = [row]
            with self.assertRaises(ValueError) as caught:
                self.parse()
            self.assertEqual(claims.diagnostic(caught.exception),
                             "claims.P136[0].mainsnak.datavalue.value.id")

    def test_nested_schema(self):
        for rows in (None, {}, [None], [statement("other")], [dict(statement(), references=[None])],
                     [dict(statement(), mainsnak=None)], [dict(statement(), rank="unknown")]):
            self.item["claims"]["P136"] = rows
            with self.assertRaises(ValueError):
                self.parse()

    def test_control(self):
        self.item["id"] = probe.WD
        body = json.dumps({"entities": {probe.WD: self.item}}).encode()
        self.assertEqual(probe.validate(pilot.WD, body), "identity-only")
        self.assertEqual(claims.diagnostic(ValueError("unexpected payload")), "ValueError")


class Accounting(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir=pilot.ROOT)
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name)/"test.json"
        self.file.write_text('{"attempts":[],"stops":{}}')
        self.fetch = Mock(return_value=(200, None, b"{}"))
        self.sleep = Mock()

    def request(self, host=pilot.WD):
        return ledger.attempt(host, "/test?discard", self.fetch, self.file, self.sleep)

    def test_shared_budget(self):
        with patch.dict(ledger.CAP, wd=2):
            self.request()
            self.request("query.wikidata.org")
            with self.assertRaises(RuntimeError):
                self.request()
        with patch.object(ledger, "TOTAL", 2), self.assertRaises(RuntimeError):
            self.request()
        self.assertEqual(self.fetch.call_count, 2)
        self.assertEqual(self.sleep.call_count, 2)
        self.sleep.assert_called_with(3)
        self.assertNotIn("discard", self.file.read_text())

    def test_blocked_mb(self):
        with self.assertRaises(RuntimeError):
            self.request(pilot.MB)
        self.fetch.assert_not_called()

    def test_retry_after(self):
        self.fetch.return_value = (503, "3600", b"")
        self.request()
        with self.assertRaises(RuntimeError):
            self.request("query.wikidata.org")
        self.assertEqual(self.fetch.call_count, 1)

    def test_count_timeout(self):
        self.fetch.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            self.request()
        self.assertEqual(len(json.loads(self.file.read_text())["attempts"]), 1)
        with self.assertRaises(RuntimeError):
            self.request()

    def test_size(self):
        self.fetch.return_value = (200, None, b"x"*(ledger.LIMIT+1))
        with self.assertRaises(ValueError):
            self.request()
        with self.assertRaises(RuntimeError):
            self.request()

    def test_lock(self):
        self.file.with_suffix(".lock").touch()
        with self.assertRaises(FileExistsError):
            self.request()
        self.fetch.assert_not_called()


class Crosswalk(unittest.TestCase):
    def test_integrity(self):
        rows = pilot.read("crosswalk.csv")
        raw = (pilot.ROOT/"crosswalk.csv").read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "37818ee0a5baebac2347cf423511f9a77e3d0e3307f718bf95a9d4b01adffd5f")
        smoke = pilot.read("smoke.csv")
        self.assertEqual([r["key"] for r in rows],
                         [str(i)+s for i in range(1, len(smoke)+1) for s in "ab"])
        verified = context.VERIFIED | context.SECOND
        self.assertEqual({r["track_qid"] for r in rows if r["status"] == "verified"}, set(verified))
        for row in rows:
            key = row["key"]
            artist = smoke[int(key[:-1])-1]
            self.assertIn(row["title"], artist["recording_"+key[-1]])
            self.assertIn(artist["artist"], row["credit_order"])
            for mbid in filter(None, row["candidate_mbid"].split("|")):
                self.assertRegex(mbid, "^"+claims.UUID+"$")
            if row["status"] == "verified":
                self.assertEqual(verified[row["track_qid"]][1], row["candidate_mbid"])
                self.assertEqual(int(row["raw_count"]), len(row["genre_qids"].split("|")) if row["genre_qids"] else 0)
            else:
                self.assertEqual((row["genre_outcome"], row["raw_count"]), ("unverified", ""))
