from dataclasses import replace
from unittest import TestCase

from backend.application.genre import Evidence, evaluate
from backend.application.metadata import Action, Correction as IdentityEdit, inspect
from backend.domain import Credit, Revision, Snapshot
from backend.genre.classify import Correction, Status, classify, correct
from backend.genre.evaluation import Reference, Split, audit, compare
from backend.genre.evidence import Level
from backend.genre.mapping import Outcome
from backend.genre.taxonomy import Genre
from genre_eval import ARTIST, SONG, VOCAB, challenge, fact, item, proof
from genre_review import prepare
from metadata_eval import catalog, record


FIRST = item(record())
LIVE = item(record(2))
REVISION = Revision("demo", "1")
GRAPH = VOCAB.graph
A = Genre("a")


def report(*items, edits=()):
    return inspect(Snapshot.from_items(REVISION, items), catalog(record(), record(2)),
                   verified_namespace="demo", corrections=edits)


class PopulationTests(TestCase):
    def test_effective_artist_limits_recording_proxy(self):
        population = report(FIRST)
        proxy = fact(level=Level.ARTIST, subject=ARTIST)
        output = evaluate(population, VOCAB, (Evidence(SONG, (proxy,)),))
        self.assertEqual(output[0].genre.effective.level, Level.ARTIST)
        wrong = replace(proxy, row=replace(proxy.row, subject=record(2, 2).primary))
        with self.assertRaises(ValueError):
            evaluate(population, VOCAB, (Evidence(SONG, (wrong,)),))

    def test_singleton_many_editions_and_protected(self):
        local = replace(FIRST, local=True, catalog=None)
        other = replace(FIRST, kind="episode")
        population = report(*([FIRST] * 100), replace(FIRST, catalog="edition"), local, other)
        packet = Evidence(SONG, (fact(),))
        output = evaluate(population, VOCAB, (packet,))
        self.assertEqual(tuple(x.link for x in output), population.links)
        self.assertEqual(output[0].assessment.confirmed, 1)
        self.assertEqual(output[0].genre.automatic, classify(SONG, VOCAB, (fact(),), verified=True))
        self.assertTrue(all(x.genre is output[0].genre for x in output[:-2]))
        self.assertTrue(all(x.genre is None for x in output[-2:]))
        self.assertEqual(output[-2].reason, "local file")

    def test_recurring_lower_bound_and_effective_correction(self):
        original = report(FIRST, LIVE, FIRST)
        hold = IdentityEdit(original.links[-1].key, Action.HOLD)
        population = report(FIRST, LIVE, FIRST, edits=(hold,))
        packet = Evidence(ARTIST, (fact(target=ARTIST, level=Level.CAREER),))
        output = evaluate(population, VOCAB, (packet,))
        self.assertEqual(output[-1].link.decision, original.links[-1].decision)
        self.assertIsNone(output[-1].link.recording)
        self.assertFalse(output[0].assessment.complete)
        self.assertEqual(output[0].assessment.confirmed, 2)
        self.assertTrue(all(x.genre.effective.subject == ARTIST for x in output))
        stale = Correction(SONG, GRAPH.version, "editor", "recording only", A)
        with self.assertRaises(ValueError):
            evaluate(population, VOCAB, edits=(stale,))
        override = replace(stale, subject=ARTIST)
        self.assertEqual(evaluate(population, VOCAB, edits=(override,))[0].genre.effective.primary, A)
        self.assertEqual(evaluate(population, VOCAB)[0].genre.effective.status, Status.UNKNOWN)

    def test_incomplete_count_and_membership(self):
        for uncertain in (replace(LIVE, recording=None, title="unmatched"),
                          replace(LIVE, recording=None, artists=(Credit("alias"),))):
            output = evaluate(report(FIRST, uncertain), VOCAB)
            self.assertIsNone(output[0].genre)
            self.assertFalse(output[0].assessment.complete)
            self.assertIsNone(output[1].genre)

    def test_namespace_lower_bound(self):
        population = report(FIRST, LIVE)
        one, two = population.links
        mixed = replace(two, recording=replace(two.recording, namespace="other"))
        result = evaluate(replace(population, links=(one, mixed)), VOCAB)
        self.assertEqual(result[0].reason, "mixed namespaces")
        self.assertEqual(result[0].assessment.confirmed, 1)
        self.assertIsNone(result[0].genre)

    def test_ordinary_manual_identity_selection(self):
        sparse = replace(FIRST, recording=None)
        original = report(sparse)
        edit = IdentityEdit(original.links[0].key, Action.RECORDING, SONG)
        output = evaluate(report(sparse, edits=(edit,)), VOCAB)
        self.assertEqual(output[0].link.decision, original.links[0].decision)
        self.assertEqual(output[0].genre.automatic.subject, SONG)
        self.assertIsNone(evaluate(original, VOCAB)[0].genre)


class EvaluationTests(TestCase):
    def setUp(self):
        self.ref = Reference("one", Split.SYNTHETIC, SONG, ("artist:a",), (A,),
                             citations=("authored",), families=("fixture",),
                             identity_review="constructed", adjudication="specified",
                             taxonomy=GRAPH.version)
        self.result = classify(SONG, VOCAB, (fact(),), verified=True)

    def score(self, ref, result, **kwargs):
        return compare((ref,), ref.split, {"test": {ref.key: result}}, GRAPH,
                       tested_families=("ink",), **kwargs)["test"]

    def test_same_provider_or_unjudged_references_excluded(self):
        for ref in (replace(self.ref, families=("ink",)), replace(self.ref, adjudication="")):
            data = self.score(ref, self.result)
            self.assertIsNone(data["broad"]["top"].value)
            self.assertEqual(data["coverage"].value, 1)
            self.assertEqual(data["unjudged"], 1)
        empty = classify(SONG, VOCAB, verified=True)
        data = self.score(self.ref, empty)
        self.assertEqual(data["broad"]["top"].value, 0)
        self.assertIsNone(data["broad"]["answered"].value)
        self.assertIsNone(data["fine"]["f1"].value)
        unknown = Reference("one", Split.SYNTHETIC, None, ())
        self.assertIsNone(self.score(unknown, empty)["coverage"].value)

    def test_import_overlap_and_manual_exclusion(self):
        row = fact()
        imported = replace(row, row=replace(row.row, origin=replace(row.row.origin,
                                                                    lineage="Fixture")))
        result = classify(SONG, VOCAB, (imported,), verified=True)
        self.assertIsNone(self.score(self.ref, result)["broad"]["top"].value)
        edit = Correction(SONG, GRAPH.version, "editor", "manual decision", A)
        with self.assertRaises(ValueError):
            self.score(self.ref, correct(result, GRAPH, edit).effective)

    def test_restricted_is_outside_common_population(self):
        restricted = classify(SONG, VOCAB, (replace(fact(), permitted=False),), verified=True)
        systems = {"first": {"one": self.result}, "other": {"one": restricted}}
        scores = compare((self.ref,), Split.SYNTHETIC, systems, GRAPH, tested_families=("ink",))
        self.assertEqual(scores["other"]["restricted"], 1)
        self.assertEqual(scores["first"]["excluded_from_pairing"], 1)
        self.assertIsNone(scores["first"]["coverage"].value)

    def test_frozen_slots_have_no_assumed_truth(self):
        slots, counts, flags = prepare()
        self.assertEqual(len(slots), 180)
        self.assertEqual(set(counts.values()), {5})
        self.assertIn("john williams", flags)
        self.assertFalse(audit(slots))
        self.assertTrue(all(not r.subject and not r.adjudication for r in slots))

    def test_overlap_and_protocol_gates(self):
        with self.assertRaises(ValueError):
            self.score(replace(self.ref, taxonomy="old"), self.result)
        unjudged = replace(self.ref, split=Split.TUNE, adjudication="")
        held = replace(unjudged, key="other", split=Split.HOLD, subject=ARTIST)
        self.assertEqual(audit((unjudged, held)), ("artist:a",))
        with self.assertRaises(ValueError):
            self.score(replace(held, subject=SONG), self.result)
        with self.assertRaises(ValueError):
            replace(self.ref, split=Split.HOLD)
        with self.assertRaises(ValueError):
            compare((unjudged, held), Split.TUNE, {"x": {"one": self.result}},
                    GRAPH, tested_families=("ink",))
        with self.assertRaises(ValueError):
            compare((self.ref,), Split.SYNTHETIC, {"x": {}}, GRAPH, tested_families=("ink",))

    def test_dependency_and_marginal_gains(self):
        x, y = fact("weave"), fact("weave", "chalk")
        baseline = classify(SONG, VOCAB, verified=True)
        dependent = classify(SONG, VOCAB, (x, y), verified=True)
        separate = classify(SONG, VOCAB, (x, y), verified=True, reviews=(proof(x, y),))
        systems = {k: {"one": v} for k, v in zip("bds", (baseline, dependent, separate))}
        data = compare((self.ref,), Split.SYNTHETIC, systems, GRAPH, tested_families=("ink",))
        self.assertEqual(data["d"]["marginal"].value, 1)
        self.assertEqual(data["d"]["independent_gain"].value, 0)
        self.assertEqual(data["d"]["disagreement"]["unknown"], 2)
        self.assertEqual(data["s"]["independent_gain"].value, 1)
        self.assertEqual(data["s"]["disagreement"]["disjoint"].value, 0)

    def test_synthetic_baselines(self):
        priority, units, graph = challenge().values()
        self.assertEqual(priority["coverage"].denominator, 10)
        self.assertEqual(units["broad"]["top"].numerator, 3)
        self.assertEqual(graph["coverage"].numerator, 6)
        self.assertEqual(graph["mapping"][Outcome.AMBIGUOUS].numerator, 1)
        self.assertEqual(graph["fine"]["top"].denominator, 3)
        self.assertLess(units["stability"].value, 1)
