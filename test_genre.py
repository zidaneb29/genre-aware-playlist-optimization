from dataclasses import replace
from unittest import TestCase

from backend.genre.classify import Correction, Method, Policy, Status, classify, correct
from backend.genre.evidence import Attribution, Level
from backend.genre.mapping import Outcome
from backend.genre.projection import AUTHORED
from backend.genre.taxonomy import Edge, EdgeType, Genre, Term
from backend.metadata.evidence import Relation
from backend.metadata.history import decode
from backend.metadata.model import Identity, Kind
from genre_eval import ARTIST, SONG, SOURCE, VOCAB, fact, proof

GRAPH = VOCAB.graph
A, B, C, D, E, F = map(Genre, "abcdef")


def run(*rows, subject=SONG, reviews=(), policy=Policy()):
    return classify(subject, VOCAB, rows, verified=True, reviews=reviews, policy=policy)


class GraphTests(TestCase):
    def test_diamond_once_and_stable_order(self):
        edges = GRAPH.edges + (Edge(B, A, EdgeType.PARENT, SOURCE),)
        graph = replace(GRAPH, edges=edges)
        self.assertEqual(graph.ancestors(D), (A, B, C))
        self.assertEqual(graph.descendants(A), (B, C, D))
        self.assertEqual(graph.parents[C], (A, B))
        self.assertEqual(graph.children[B], (C,))
        self.assertEqual(graph.components(), ((A, B, C, D), (E, F)))
        self.assertEqual(graph.order, replace(graph, edges=edges[::-1],
                                              concepts=graph.concepts[::-1]).order)
        self.assertLess(graph.order.index(A), graph.order.index(D))
        result = classify(SONG, replace(VOCAB, graph=graph, version="diamond"),
                          (fact("Amber weave"),), verified=True,
                          policy=Policy(projection=replace(AUTHORED, version="diamond",
                                                          broad=(A, E), fine=(B, C, D, F))))
        self.assertEqual(dict(result.explanation.support)[A], (0,))
        self.assertEqual(result.primary, A)

    def test_nonhierarchical_cycles_do_not_connect(self):
        edges = (Edge(A, E, EdgeType.FUSION, SOURCE), Edge(A, F, EdgeType.FUSION, SOURCE),
                 Edge(E, A, EdgeType.INFLUENCE, SOURCE))
        with self.assertRaises(ValueError):
            replace(GRAPH, edges=edges[:1])
        graph = replace(GRAPH, edges=GRAPH.edges + edges)
        self.assertEqual(graph.components(), GRAPH.components())
        self.assertEqual(graph.ancestors(A), ())

    def test_bad_nodes_edges_and_cycles(self):
        for edge in (GRAPH.edges[0], Edge(A, D, EdgeType.PARENT, SOURCE),
                     Edge(A, Genre("absent"), EdgeType.FUSION, SOURCE)):
            with self.assertRaises(ValueError):
                replace(GRAPH, edges=GRAPH.edges + (edge,))
        with self.assertRaises(ValueError):
            replace(GRAPH, concepts=GRAPH.concepts * 2)
        with self.assertRaises(ValueError):
            Genre("Unknown")
        with self.assertRaises(ValueError):
            Edge(A, A, EdgeType.PARENT, SOURCE)
        with self.assertRaises(ValueError):
            replace(GRAPH, concepts=list(GRAPH.concepts))

    def test_unicode_language_context_and_preserved_raw(self):
        alias = replace(VOCAB.rules[0], term=Term("Écho 星", "fr"), context="local")
        vocab = replace(VOCAB, rules=VOCAB.rules + (alias,))
        raw = "  E\u0301CHO  星 "
        self.assertEqual(vocab.lookup("ink", "1", raw, "fr", "local").candidates, (A,))
        for text, language in ((raw, None), ("echo 星", "fr")):
            self.assertEqual(vocab.lookup("ink", "1", text, language, "local").outcome,
                             Outcome.UNKNOWN)
        self.assertEqual(vocab.lookup("ink", "1", raw, "fr").outcome, Outcome.UNKNOWN)
        row = replace(fact(raw), language="fr", context="local")
        result = classify(SONG, vocab, (row,), verified=True)
        self.assertEqual(result.explanation.observations[0].evidence.row.raw, raw)

    def test_paths_overrides_exclusions_and_unknown(self):
        self.assertEqual(VOCAB.lookup("ink", "1", "step").candidates, (D, F))
        self.assertEqual(VOCAB.lookup("chalk", "1", "step").candidates, (F,))
        self.assertEqual(VOCAB.lookup("chalk", "2", "step").outcome, Outcome.UNKNOWN)
        for text, status in [("coastal", Outcome.EXCLUDED), ("glass swing", Outcome.UNKNOWN),
                             ("Hollow---weave", Outcome.UNKNOWN), ("---weave", Outcome.INVALID),
                             ("Lattice--- Woven pulse", Outcome.MAPPED), ("", Outcome.INVALID)]:
            self.assertEqual(VOCAB.lookup("ink", "1", text).outcome, status)

    def test_duplicate_and_stale_rules(self):
        rule = VOCAB.rules[0]
        for bad in (rule, replace(rule, term=Term(" Lattice "), candidates=(B,)),
                    replace(rule, taxonomy="old"), replace(rule, candidates=(Genre("z"),)),
                    replace(rule, term=Term("other"), override=True)):
            with self.assertRaises(ValueError):
                replace(VOCAB, rules=VOCAB.rules + (bad,))


class EvidenceTests(TestCase):
    def test_history_adapter_context_and_column_order(self):
        song = Identity(Kind.RECORDING, "mbid", "11111111-1111-4111-8111-111111111111")
        group = "22222222-2222-4222-8222-222222222222"
        raw = [(1, 2, song.value, group, '["Ribbon", "Lattice"]')]
        annotations = tuple(decode(song, raw, {1: ("ink", "train")}, None))
        rows = tuple(Attribution(song, row, Level.HISTORY, "synthetic", True)
                     for row in annotations)
        rules = tuple(replace(r, dataset=annotations[0].origin.version)
                      for r in VOCAB.rules if r.provider == "ink")
        vocab = replace(VOCAB, rules=rules, version="synthetic history")
        for order in (rows, rows[::-1]):
            result = classify(song, vocab, order, verified=True)
            self.assertEqual(result.selected, (A, B))
            self.assertEqual(result.level, Level.HISTORY)
            self.assertEqual(len(result.explanation.observations), 2)
        with self.assertRaises(ValueError):
            replace(rows[0], level=Level.DIRECT)

    def test_identity_rights_and_abstention(self):
        self.assertEqual(run().status, Status.UNKNOWN)
        self.assertEqual(run(fact("step")).status, Status.AMBIGUOUS)
        self.assertEqual(run(fact("coastal")).status, Status.INSUFFICIENT)
        self.assertEqual(run(fact("x\x00")).status, Status.REVIEW)
        self.assertEqual(run(replace(fact(), permitted=False)).status, Status.RIGHTS)
        result = classify(SONG, VOCAB, (fact(),), verified=False)
        self.assertEqual(result.status, Status.IDENTITY)
        self.assertIsNone(result.explanation.observations[0].mapping)
        with self.assertRaises(ValueError):
            correct(result, GRAPH, Correction(SONG, GRAPH.version, "editor", "hold", A))

    def test_duplicate_event_paths_and_unknown_lineage(self):
        a = fact("weave")
        b = replace(a, row=replace(a.row, origin=replace(a.row.origin, channel="mirror")))
        c = fact("Lattice---Woven pulse")
        d = replace(c, row=replace(c.row, origin=replace(c.row.origin, event=None,
                                                         verified_lineage=False, lineage=None)))
        result = run(a, a, b, c, d)
        observations = result.explanation.observations
        self.assertEqual(len(observations), 5)
        self.assertIn(Relation.DUPLICATE.value, observations[1].trace.reasons)
        self.assertIn(Relation.EVENT.value, observations[2].trace.reasons)
        self.assertIn(Relation.UNKNOWN.value, observations[-1].trace.reasons)
        self.assertEqual(dict(result.explanation.support)[C], (0,))
        self.assertEqual(result.fine, ())
        self.assertEqual(result.broad, (A, B))
        self.assertEqual(run(a).selected, result.selected)

    def test_shared_import_and_indirect_dependency(self):
        a, b, c = (fact("weave", name) for name in ("ink", "chalk", "reed"))
        review = proof(a, b)
        self.assertEqual(run(a, b, reviews=(review,)).fine, (C,))
        self.assertEqual(run(a, c, b, reviews=(review,)).fine, (C,))
        self.assertEqual(run(a, c, b, reviews=(review,),
                             policy=Policy.baseline(Method.HIERARCHY)).fine, ())
        shared = tuple(replace(x, family="historical imports") for x in (a, b))
        self.assertEqual(run(*shared, reviews=(review,)).fine, ())
        with self.assertRaises(ValueError):
            run(a, c, reviews=(review,))
        with self.assertRaises(ValueError):
            run(a, b, reviews=("independent",))
        with self.assertRaises(ValueError):
            proof(a, a)

    def test_non_evidence_cannot_bridge_independent_sources(self):
        a, b, other = (fact("weave", name) for name in ("ink", "chalk", "reed"))
        for ignored in (replace(other, permitted=False), replace(other, level=Level.CONTEXT)):
            result = run(a, ignored, b, reviews=(proof(a, b),))
            self.assertEqual(result.fine, (C,))
            trace = result.explanation.observations[1]
            self.assertIsNone(trace.mapping)
            self.assertEqual(trace.disposition, "context" if ignored.permitted else "restricted")
        family = (replace(a, family="Shared"), replace(b, family=" shared "))
        self.assertFalse(run(*family, reviews=(proof(a, b),)).fine)

    def test_lineage_verified_and_possible(self):
        a, b = fact(), fact(source="chalk")
        for verified, expected in ((True, Relation.SHARED), (False, Relation.POSSIBLE)):
            other = replace(b, row=replace(b.row, origin=replace(
                b.row.origin, lineage="ink", verified_lineage=verified)))
            self.assertIn(expected.value, run(a, other).explanation.observations[1].trace.reasons)
            with self.assertRaises(ValueError):
                proof(a, other)

    def test_specificity_and_disagreement(self):
        a, b, c = fact(), fact(source="chalk"), fact("Amber weave", "reed")
        reviews = (proof(a, b), proof(b, c), proof(a, c))
        result = run(a, b, c, reviews=reviews)
        self.assertEqual(result.primary, A)
        self.assertFalse(result.fine)
        self.assertEqual(result, run(a, b, c, reviews=reviews))
        self.assertEqual(result.selected, run(c, a, b, reviews=reviews).selected)
        conflict = fact("Hollow", "chalk")
        mixed = run(a, conflict, reviews=(proof(a, conflict),))
        self.assertEqual(mixed.status, Status.MIXED)
        self.assertIsNone(mixed.primary)
        self.assertEqual(mixed.alternatives, (A, E))
        self.assertFalse(run(c, policy=Policy(method=Method.UNITS)).selected)
        with self.assertRaises(ValueError):
            Policy(fine_minimum=True)

    def test_fallback_precedence_and_context(self):
        group = Identity(Kind.GROUP, "demo", "g")
        release = fact("Ribbon", level=Level.RELEASE, subject=group)
        artist = fact("Hollow", level=Level.ARTIST, subject=ARTIST)
        historical = fact(level=Level.HISTORY, group=group)
        context = replace(historical, level=Level.CONTEXT)
        self.assertEqual(run(context, artist).level, Level.ARTIST)
        self.assertEqual(run(release, artist).primary, B)
        self.assertEqual(run(release, historical).level, Level.HISTORY)
        self.assertEqual(run(historical, fact("Hollow")).primary, E)
        self.assertTrue(run(release).fallback)
        with self.assertRaises(ValueError):
            replace(historical, level=Level.RELEASE)
        with self.assertRaises(ValueError):
            replace(release, level=Level.DIRECT)
        with self.assertRaises(ValueError):
            replace(release, applicable=False)
        with self.assertRaises(ValueError):
            run(replace(artist, target=Identity(Kind.RECORDING, "demo", "other")))

    def test_periods_and_reissue_caps(self):
        group = Identity(Kind.GROUP, "demo", "g")
        early = fact(target=ARTIST, subject=group, level=Level.PERIOD, period="early")
        edition = fact("Hollow", "chalk", ARTIST, Level.PERIOD,
                       Identity(Kind.RELEASE, "demo", "e"), group, "late")
        result = run(early, edition, subject=ARTIST, reviews=(proof(early, edition),))
        self.assertEqual(result.level, Level.PARTIAL)
        self.assertFalse(result.explanation.ledger.compatible(0, 1))
        self.assertTrue(result.explanation.ledger.independent)
        late = replace(edition, row=replace(edition.row, group=replace(group, value="g2")))
        diverse = run(early, late, subject=ARTIST)
        self.assertEqual(diverse.level, Level.PERIOD)
        self.assertEqual(diverse.selected, (A, E))
        self.assertFalse(diverse.complete)
        career = fact("Ribbon", target=ARTIST, level=Level.CAREER)
        self.assertEqual(run(early, late, career, subject=ARTIST).primary, B)

    def test_sample_distinctness_and_style_review(self):
        group = Identity(Kind.GROUP, "demo", "g")
        first = fact(target=ARTIST, level=Level.SAMPLE, subject=SONG, group=group)
        second = replace(first, row=replace(first.row, group=replace(group, value="two")))
        self.assertEqual(run(first, second, subject=ARTIST).level, Level.PARTIAL)
        distinct = replace(second, row=replace(second.row, subject=replace(SONG, value="live")))
        self.assertEqual(run(first, distinct, subject=ARTIST).level, Level.SAMPLE)
        a, b = (fact(source=s, target=ARTIST, level=Level.STYLE) for s in ("ink", "chalk"))
        self.assertEqual(run(a, b, subject=ARTIST).level, Level.PARTIAL)
        self.assertEqual(run(a, b, subject=ARTIST, reviews=(proof(a, b),)).level, Level.STYLE)

    def test_scope_select_override_and_reversal(self):
        result = run(fact(), fact("Hollow", "chalk"))
        edit = Correction(SONG, GRAPH.version, "editor", "reviewed conflict", E)
        for choice in (E, F, Status.REVIEW, Status.UNKNOWN):
            decision = correct(result, GRAPH, replace(edit, choice=choice))
            self.assertEqual(decision.effective.level, Level.MANUAL)
            self.assertEqual(decision.effective.primary or decision.effective.status, choice)
            self.assertIs(correct(decision.automatic, GRAPH).effective, result)
        for bad in (replace(edit, subject=ARTIST), replace(edit, taxonomy="old"),
                    replace(edit, choice=Genre("missing"))):
            with self.assertRaises(ValueError):
                correct(result, GRAPH, bad)
        self.assertEqual(correct(run(subject=ARTIST), GRAPH, replace(edit, subject=ARTIST))
                         .effective.primary, E)
