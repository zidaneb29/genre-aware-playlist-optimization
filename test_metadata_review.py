"""Independent review regressions using authored inputs only."""
from dataclasses import replace
import unittest

from backend.application.metadata import Action, Correction, Effect, inspect
from backend.domain import Credit, Item, Revision, Snapshot
from backend.metadata.catalog import Offline, Scope, State
from backend.metadata.evidence import Annotation, Origin, Relation, bundles, relation
from backend.metadata.match import Outcome, Policy, resolve
from backend.metadata.model import Candidate, Context, Identity, Kind
from metadata_eval import catalog, record


def snapshot(*items):
    return Snapshot.from_items(Revision("review", "one"), items)


def report(snap, index, *edits):
    return inspect(snap, index, verified_namespace="demo", corrections=edits)


class Review(unittest.TestCase):
    def setUp(self):
        self.a = record()
        self.b = replace(record(2), title=self.a.title)
        self.item = Item("track", "available", False, "Tide 1",
                         (Credit("Sól 1", "a1"),), "one", "r1")
        self.index = catalog(self.a, self.b)

    def test_override_and_reversal(self):
        snap = snapshot(self.item, self.item)
        original = report(snap, self.index)
        key = snap.keys[0]
        for ack, reason in ((False, "review"), (True, " ")):
            with self.assertRaises(ValueError):
                Correction(key, Action.OVERRIDE, self.b.recording, ack, reason)
        with self.assertRaises(ValueError):
            report(snap, self.index, Correction(key, Action.RECORDING, self.b.recording))
        edit = Correction(key, Action.OVERRIDE, self.b.recording, True, "checked edition credits")
        corrected, untouched = report(snap, self.index, edit).links
        self.assertEqual(corrected.effect, Effect.OVERRIDDEN)
        self.assertEqual(corrected.recording, self.b.recording)
        self.assertEqual(corrected.decision, original.links[0].decision)
        self.assertEqual(corrected.decision.selected, self.a)
        self.assertIn("recording", corrected.reviewed[0].conflicts)
        self.assertEqual(untouched, original.links[1])
        self.assertEqual(report(snap, self.index), original)

    def test_artist_incompatibility(self):
        snap = snapshot(self.item)
        other = record(2, 2)
        with self.assertRaises(ValueError):
            report(snap, catalog(self.a, other), Correction(
                snap.keys[0], Action.OVERRIDE, other.recording, True, "review"))
        with self.assertRaises(ValueError):
            report(snap, self.index, Correction(snap.keys[0], Action.ARTIST, other.primary))
        with self.assertRaises(ValueError):
            Correction(snap.keys[0], Action.OVERRIDE, other.primary, True, "review")

    def test_selection_effects(self):
        provisional = snapshot(replace(self.item, title="Tide 1 (edition)"))
        choice = Correction(provisional.keys[0], Action.RECORDING, self.a.recording)
        selected = report(provisional, self.index, choice).links[0]
        self.assertEqual(selected.decision.outcome, Outcome.PROVISIONAL)
        self.assertEqual(selected.effect, Effect.SELECTED)
        self.assertEqual(selected.recording, self.a.recording)
        snap = snapshot(replace(self.item, recording=None))
        edit = Correction(snap.keys[0], Action.RECORDING, self.a.recording)
        single = report(snap, catalog(self.a), edit).links[0]
        self.assertEqual(single.effect, Effect.SELECTED)
        self.assertIsNone(single.decision.selected)
        self.assertEqual(report(snap, self.index, edit).links[0].effect, Effect.RESOLVED)
        with self.assertRaises(ValueError):
            report(snap, catalog(self.a, self.b, limit=1), edit)
        for action, effect in ((Action.HOLD, Effect.HELD), (Action.REJECT, Effect.REJECTED)):
            change = Correction(edit.key, action, None if action == Action.HOLD else edit.target)
            self.assertEqual(report(snap, self.index, change).links[0].effect, effect)

    def test_membership_uncertainty(self):
        for name in ("Sól 1", "星野", "Sol Norte"):
            unknown = replace(self.item, artists=(Credit(name),), recording=None)
            snap = snapshot(self.item, unknown)
            result = report(snap, self.index)
            group = result.assess(self.a.primary)
            self.assertEqual(group.confirmed, 1)
            self.assertEqual(group.possible, (snap.keys[1],))
            self.assertEqual(group.name_or_candidate_hints, group.possible)
            self.assertIsNone(result.distinct(self.a.primary))
            fixed = report(snap, self.index, Correction(snap.keys[1], Action.ARTIST, self.a.primary))
            self.assertEqual(fixed.assess(self.a.primary).unresolved, (snap.keys[1],))
            self.assertIsNone(fixed.distinct(self.a.primary))

    def test_excludable_and_absent(self):
        other = record(3, 3)
        same_name = replace(self.item, artists=(Credit("Sól 1", "a3"),), recording="r3")
        unknown = replace(same_name, artists=(Credit("Sól 3"),))
        result = report(snapshot(self.item, same_name, unknown), catalog(self.a, other))
        self.assertEqual(result.distinct(self.a.primary), 1)
        self.assertEqual(result.distinct(record(4, 4).primary), 0)
        self.assertIsNone(result.distinct(other.primary))
        conflict = report(snapshot(self.item, replace(same_name, recording="r1")), self.index)
        self.assertFalse(conflict.assess(self.a.primary).complete)
        self.assertFalse(conflict.assess(other.primary).complete)

    def test_uncrosswalked_recordings(self):
        other = replace(self.b, recording=replace(self.b.recording, namespace="other"))
        snap = snapshot(self.item, self.item)
        corrected = report(snap, catalog(self.a, other), Correction(
            snap.keys[1], Action.OVERRIDE, other.recording, True, "reviewed alternate source"))
        group = corrected.assess(self.a.primary)
        self.assertTrue(group.mixed_namespaces)
        self.assertEqual(group.confirmed, 1)
        self.assertIsNone(corrected.distinct(self.a.primary))

    def test_prolific_artist(self):
        rows = [record(i) for i in range(1000)]
        a, b = catalog(*rows), catalog(*reversed(rows))
        query = rows[-1]
        self.assertEqual(resolve(query, a).selected, query)
        self.assertEqual(a.find(query).scope, Scope.EXACT)
        broad = replace(query, recording=None)
        self.assertEqual(a.find(broad), b.find(broad))
        self.assertEqual(a.find(broad).state, State.TRUNCATED)
        self.assertIsNone(resolve(broad, a).selected)

    def test_exact_observation_truncation(self):
        rows = [Candidate(self.a, str(n)) for n in range(65)]
        full = Offline(rows + rows, limit=65)
        self.assertEqual(len(full.find(self.a).rows), 65)
        result = resolve(self.a, Offline(rows))
        self.assertEqual(result.retrieval, State.TRUNCATED)
        self.assertEqual(result.scope, Scope.EXACT)
        self.assertIsNone(result.selected)

    def test_track_conflict_outside_artist_pool(self):
        ctx = Context(track=Identity(Kind.TRACK, "demo", "t1"))
        a = replace(self.a, context=ctx)
        unrelated = replace(record(999, 999), context=ctx)
        result = resolve(a, catalog(a, *(record(i) for i in range(2, 150)), unrelated))
        self.assertEqual(result.outcome, Outcome.CONFLICT)
        self.assertEqual(len(result.ranked), 2)
        self.assertIn("release track", result.reason)
        self.assertIsNone(resolve(a, catalog(a, unrelated, limit=1)).selected)
        snap = snapshot(self.item)
        with self.assertRaises(ValueError):
            report(snap, catalog(a, unrelated),
                   Correction(snap.keys[0], Action.RECORDING, a.recording))

    def test_shared_context_and_contradictions(self):
        ctx = Context(track=Identity(Kind.TRACK, "demo", "t1"),
                      release=Identity(Kind.RELEASE, "demo", "l1"),
                      group=Identity(Kind.GROUP, "demo", "g1"))
        work = Identity(Kind.WORK, "demo", "w1")
        a = replace(self.a, context=ctx, work=work)
        edition = replace(a, context=replace(ctx, track=replace(ctx.track, value="t2"), edition="new"))
        other = replace(self.b, context=replace(ctx, track=replace(ctx.track, value="t3")), work=work)
        self.assertEqual(resolve(a, catalog(a, edition, other)).outcome, Outcome.ACCEPTED)
        guest = replace(a, credits=a.credits + record(3, 3).credits)
        pairs = [(a, replace(a, work=replace(work, value="w2"))),
                 (a, replace(a, credits=record(3, 3).credits)),
                 (guest, replace(a, credits=a.credits + record(4, 4).credits))]
        for left, right in pairs:
            self.assertEqual(resolve(left, catalog(left, right)).outcome, Outcome.CONFLICT)

    def test_catalog_duration_spread_without_query_duration(self):
        query = replace(self.a, duration_ms=None)
        long = replace(self.a, duration_ms=240000)
        self.assertEqual(resolve(query, catalog(self.a, long)).outcome, Outcome.CONFLICT)
        for compatible in (query, replace(long, reliable=False), replace(self.a, duration_ms=183000)):
            self.assertEqual(resolve(query, catalog(self.a, compatible)).outcome, Outcome.ACCEPTED)
        pair = catalog(self.a, replace(self.a, duration_ms=183000))
        self.assertEqual(resolve(query, pair, Policy(tolerance_ms=2999)).outcome, Outcome.CONFLICT)

    def test_version_contradiction_requires_override(self):
        studio = replace(self.a, version="Studio")
        index = catalog(studio, replace(self.a, version="Live"))
        snap = snapshot(self.item)
        key = snap.keys[0]
        with self.assertRaises(ValueError):
            report(snap, index, Correction(key, Action.RECORDING, self.a.recording))
        edit = Correction(key, Action.OVERRIDE, self.a.recording, True, "checked performance")
        link = report(snap, index, edit).links[0]
        self.assertEqual(link.decision.outcome, Outcome.CONFLICT)
        self.assertEqual(link.effect, Effect.OVERRIDDEN)
        self.assertEqual(link.recording, self.a.recording)
        self.assertEqual(link.decision, report(snap, index).links[0].decision)
        same = replace(studio, version=" STUDIO ")
        self.assertEqual(resolve(studio, catalog(studio, same)).outcome, Outcome.ACCEPTED)
        for version in ("2020 Remaster", "Studio (Remastered)"):
            pair = catalog(studio, replace(studio, version=version))
            self.assertEqual(resolve(studio, pair).outcome, Outcome.PROVISIONAL)
        live = replace(studio, version="Live (Remastered)")
        self.assertEqual(resolve(self.a, catalog(studio, live)).outcome, Outcome.CONFLICT)

    def test_track_release_ownership(self):
        ctx = Context(track=Identity(Kind.TRACK, "demo", "t1"),
                      release=Identity(Kind.RELEASE, "demo", "l1"),
                      group=Identity(Kind.GROUP, "demo", "g1"))
        a = replace(self.a, context=ctx)
        second = replace(ctx, release=replace(ctx.release, value="l2"))
        b = replace(a, context=second)
        self.assertEqual(resolve(self.a, catalog(a, b)).outcome, Outcome.CONFLICT)
        self.assertEqual(resolve(a, catalog(b)).outcome, Outcome.CONFLICT)
        for context in (replace(second, track=replace(ctx.track, value="t2"), edition="Deluxe"),
                        replace(ctx, release=None), replace(second, track=None),
                        replace(second, release=replace(second.release, namespace="other"))):
            self.assertEqual(resolve(a, catalog(a, replace(a, context=context))).outcome,
                             Outcome.ACCEPTED)

    def test_lineage_across_partitions(self):
        origin = Origin("source", "archive", "v1", "MIT", "synthetic", event="e",
                        lineage="family", verified_lineage=True)
        a = Annotation(self.a.recording, Kind.RECORDING, "Cloud", origin,
                       Identity(Kind.GROUP, "demo", "g1"))
        b = replace(a, level=Kind.RELEASE, group=replace(a.group, value="g2"),
                    origin=replace(origin, channel="import"))
        self.assertEqual(len(bundles((a, a, b))), 2)
        self.assertEqual(relation(a, a), Relation.DUPLICATE)
        self.assertEqual(relation(a, b, independence_reference="review"), Relation.EVENT)
        c = replace(b, origin=replace(b.origin, event="other"))
        self.assertEqual(relation(a, c), Relation.SHARED)
        d = replace(c, origin=replace(c.origin, lineage="different"))
        self.assertEqual(relation(a, d), Relation.POSSIBLE)
        self.assertEqual(relation(a, d, independence_reference="review"), Relation.INDEPENDENT)
        unknown = replace(d, origin=replace(d.origin, lineage=None, verified_lineage=False))
        self.assertEqual(relation(a, unknown), Relation.UNKNOWN)
