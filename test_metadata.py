from dataclasses import FrozenInstanceError, replace
from datetime import date
import unittest

from backend.application.metadata import Action, Correction, inspect
from backend.domain import Credit, Item, Revision, Snapshot
from backend.metadata.catalog import Batch, State, loose, strict
from backend.metadata.match import adjudicate, Outcome, Policy, resolve
from backend.metadata.model import Artist, Context, Identity, Kind, Observation
from metadata_eval import catalog, evaluate, record


class Matching(unittest.TestCase):
    def setUp(self):
        self.a = record()
        self.b = replace(record(2), title=self.a.title)

    def test_bad_inputs(self):
        for change in (dict(duration_ms=True), dict(duration_ms=-1), dict(credits=[]),
                       dict(credits=(None,)), dict(reliable=1), dict(recording=self.a.primary),
                       dict(isrc="abc"), dict(context=()), dict(work=self.a.recording)):
            with self.assertRaises(ValueError):
                replace(self.a, **change)
        for ns, value in (("mbid", "x"), ("qid", "Q0"), ("demo", " id"), ("isrc", "a")):
            with self.assertRaises(ValueError):
                Identity(Kind.RECORDING, ns, value)
        with self.assertRaises(ValueError):
            Artist("guest", aliases=["x"])
        with self.assertRaises(ValueError):
            Context(track=self.a.recording)
        with self.assertRaises(ValueError):
            Policy(margin=False)
        self.assertIs(resolve(None, catalog()).outcome, Outcome.INVALID)

    def test_unicode_and_display(self):
        q = Observation("  Straße   SÓL  ")
        self.assertEqual(strict(q.title), "strasse sól")
        self.assertEqual(q.title, "  Straße   SÓL  ")
        self.assertEqual(loose("L’été"), loose("L'ete"))
        self.assertNotEqual(strict("L’été"), strict("L'ete"))
        self.assertEqual(loose("星 野"), "星野")
        with self.assertRaises(FrozenInstanceError):
            q.title = "changed"

    def test_alias_index_and_relaxed_collision(self):
        index = catalog(self.a, self.a)
        for spelling in ("星野", "Sol Norte", "Sol 1"):
            q = Observation(None, (Artist(spelling),))
            self.assertEqual(len(index.find(q).rows), 1)
            self.assertIs(resolve(q, index).outcome, Outcome.INSUFFICIENT)
        q = replace(self.a, credits=(Artist("Sol 1", self.a.primary),))
        self.assertIs(resolve(q, index).outcome, Outcome.PROVISIONAL)

    def test_versions_and_parentheses(self):
        for suffix in ("Live at Hall", "Remix", "Acoustic", "Demo", "Instrumental",
                       "Radio edit", "Extended mix", "Rerecording", "Remaster",
                       "Alternate take", "North Stage 2", "My Love"):
            q = replace(self.a, title=f"{self.a.title} ({suffix})")
            self.assertIs(resolve(q, catalog(self.a)).outcome, Outcome.PROVISIONAL)
            self.assertIs(resolve(replace(self.a, version=suffix),
                                  catalog(replace(self.a, version="studio"))).outcome,
                          Outcome.PROVISIONAL if suffix == "Remaster" else Outcome.CONFLICT)
        edition = replace(self.a, context=Context(edition="Remastered", released=date(2020, 1, 1)))
        self.assertIs(resolve(edition, catalog(self.a)).outcome, Outcome.ACCEPTED)

    def test_ordered_credit_veto(self):
        a, b = self.a.credits[0], record(3, 3).credits[0]
        c = record(4, 4).credits[0]
        row = replace(self.a, credits=(a, b, c))
        for order in ((b, a, c), (a, c, b)):
            self.assertIs(resolve(replace(row, credits=order), catalog(row)).outcome,
                          Outcome.CONFLICT)
        self.assertIsNone(resolve(replace(row, credits=(Artist(a.name), b, c)),
                                  catalog(row)).selected)

    def test_external_id_and_missing_metadata(self):
        c = replace(self.a, isrc="USAAA1200001")
        q = Observation(None, isrc=c.isrc)
        r = resolve(q, catalog(c))
        self.assertIs(r.outcome, Outcome.INSUFFICIENT)
        self.assertIsNone(dict(r.ranked[0].points)["duration"])
        self.assertIsNone(resolve(Observation(c.title), catalog(c)).selected)
        other = replace(c.recording, namespace="other")
        self.assertIsNone(resolve(replace(c, recording=other), catalog(c)).selected)

    def test_duration_and_thresholds(self):
        q = replace(self.a, duration_ms=183001)
        self.assertIs(resolve(q, catalog(self.a)).outcome, Outcome.CONFLICT)
        self.assertIs(resolve(q, catalog(self.a), Policy(tolerance_ms=3001)).outcome,
                      Outcome.ACCEPTED)
        r = resolve(replace(q, reliable=False), catalog(self.a))
        self.assertIsNone(dict(r.ranked[0].points)["duration"])
        self.assertIsNone(resolve(self.a, catalog(self.a), Policy(minimum=30)).selected)

    def test_competition_and_truncation(self):
        q = replace(self.a, recording=None)
        r = resolve(q, catalog(self.a, self.b))
        self.assertIs(r.outcome, Outcome.AMBIGUOUS)
        self.assertEqual(r, resolve(q, catalog(self.b, self.a)))
        short = resolve(self.a, catalog(self.b, self.a, limit=1))
        self.assertEqual(short.retrieval, State.OK)
        self.assertEqual(short.selected, self.a)
        bad = replace(self.a, duration_ms=90000)
        self.assertIs(resolve(self.a, catalog(bad, self.a)).outcome, Outcome.CONFLICT)

    def test_failures_not_absence(self):
        for state, outcome in ((State.RESTRICTED, Outcome.RESTRICTED),
                               (State.UNAVAILABLE, Outcome.UNAVAILABLE), (State.OK, Outcome.EMPTY)):
            self.assertIs(adjudicate(self.a, Batch(state)).outcome, outcome)

    def test_synthetic_accounting(self):
        stats = evaluate(False)
        self.assertEqual(stats["wrong"], 0)
        self.assertEqual(stats["accepted"] + stats["abstained"], stats["targets"])
        self.assertGreater(stats["correct"], 0)
        self.assertLess(stats["unique_first"], stats["rank1"])


class Integration(unittest.TestCase):
    def setUp(self):
        self.item = Item("track", "available", False, "Tide 1",
                         (Credit("Sól 1", "a1"),), "edition", "r1")
        self.index = catalog(record(), replace(record(2), title="Tide 1"))
        self.revision = Revision("test", "one")

    def test_occurrences_editions_and_performances(self):
        rows = [self.item, self.item, replace(self.item, catalog="deluxe"),
                replace(self.item, catalog="live", recording="r2"),
                Item("track", "available", True, None, ()),
                Item("episode", "available", False, "Show", ())]
        snapshot = Snapshot.from_items(self.revision, rows)
        report = inspect(snapshot, self.index, verified_namespace="demo")
        self.assertEqual(tuple(x.key for x in report.links), snapshot.keys)
        self.assertEqual((report.catalog_count, report.searches), (3, 2))
        self.assertEqual(report.distinct(record().primary), 2)
        self.assertTrue(all(x.artist is None for x in report.links[-2:]))
        self.assertEqual(snapshot, Snapshot.from_items(self.revision, rows))

    def test_unresolved_and_guest(self):
        sparse = replace(self.item, recording=None)
        guest = replace(self.item, artists=(Credit("Unknown"), *self.item.artists))
        snap = Snapshot.from_items(self.revision, [self.item, sparse, guest])
        report = inspect(snap, self.index, verified_namespace="demo")
        self.assertIsNone(report.distinct(record().primary))
        self.assertIsNone(report.links[-1].artist)
        edit = Correction(snap.keys[1], Action.RECORDING, record().recording)
        fixed = inspect(snap, self.index, verified_namespace="demo", corrections=(edit,))
        self.assertIsNone(fixed.distinct(record().primary))
        self.assertEqual(fixed.links[1].decision, report.links[1].decision)

    def test_scoped_and_reversible(self):
        snap = Snapshot.from_items(self.revision, [self.item] * 2)

        def run(*edits):
            return inspect(snap, self.index, verified_namespace="demo", corrections=edits)

        original = run()
        for action, target in ((Action.REJECT, record().recording), (Action.HOLD, None),
                               (Action.OVERRIDE_ARTIST, record(2, 2).primary)):
            edit = Correction(snap.keys[0], action, target, action is Action.OVERRIDE_ARTIST,
                              "reviewed first credit")
            fixed = run(edit)
            self.assertIsNone(fixed.links[0].recording)
            self.assertEqual(fixed.links[1], original.links[1])
            self.assertEqual(fixed.links[0].original, original.links[0].original)
            self.assertEqual(run(), original)
            with self.assertRaises(ValueError):
                run(edit, edit)
            with self.assertRaises(ValueError):
                run(replace(edit, key=replace(edit.key, digest="stale")))
        with self.assertRaises(ValueError):
            run(Correction(snap.keys[0], Action.RECORDING,
                           replace(record().recording, namespace="another")))
