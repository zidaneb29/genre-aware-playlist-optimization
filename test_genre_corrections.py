from dataclasses import replace
from datetime import date, datetime, timezone
from itertools import combinations, permutations
from unittest import TestCase

from backend.application.genre import Evidence, membership_index, evaluate
from backend.genre.classify import (Correction, Fallback, Method, Policy, ReviewVeto, Status,
                                    Support, classify, correct)
from backend.genre.evaluation import (Reference, Split, compare, disagreement, label_gains)
from backend.genre.evidence import Level
from backend.genre.mapping import Vocabulary
from backend.genre.projection import Projection
from backend.genre.provenance import FamilyReview, Scope
from backend.genre.taxonomy import Concept, Edge, EdgeType, Genre, Taxonomy, Term
from backend.metadata.model import Kind
from genre_comparison import event, panel, review
from genre_eval import ARTIST, SONG, SOURCE, VOCAB, fact, proof
from test_genre_application import FIRST, LIVE, report

A, B, C, D, E, F = map(Genre, "abcdef")


def decide(rows, reviews=(), **kwargs):
    return classify(SONG, VOCAB, rows, verified=True, reviews=reviews, **kwargs)


class ProofTests(TestCase):
    def test_bounded_ranking_ties_four_and_three(self):
        rows = tuple(event(i, "Lattice" if i < 4 else "Hollow") for i in range(7))
        proofs = tuple(review(a, b) for a, b in combinations(rows, 2))
        policy = Policy(support=Support.WITNESSES)
        result = decide(rows, proofs, policy=policy)
        self.assertEqual(result.selected, (A, E))
        self.assertEqual([len(w) for _, w in result.explanation.support], [3, 3])
        self.assertEqual(decide(rows, proofs, policy=replace(policy, fine_minimum=4)).primary, A)
        self.assertIs(Policy().support, Support.ORDINAL)

    def test_audit_permutations_and_actual_bridge(self):
        for name, rows, certs in panel():
            if name in ("Lattice", "Hollow", "three-v-two"):
                continue
            for order in permutations(rows):
                result = decide(order, certs)
                self.assertEqual(result.level, Level.DIRECT)
                if name == "proven":
                    self.assertTrue(result.explanation.ledger.conflicts)
                    self.assertEqual(result.selected, (A, B))
                else:
                    self.assertEqual(result.selected, (C,), name)
                    ids = dict(result.explanation.support)[C]
                    ledger = result.explanation.ledger
                    self.assertEqual({ledger.events[i] for i in ids}, set(certs[0].key))

    def test_direction_and_cycle(self):
        a, b, mix = (event(i) for i in range(3))
        mix = replace(mix, derived_from=(a.row, b.row))
        result = decide((a, b, mix), (review(a, b), review(a, mix), review(b, mix)))
        ledger = result.explanation.ledger
        self.assertEqual(len(ledger.conflicts), 2)
        self.assertEqual(len(ledger.independent), 1)
        self.assertEqual(result.fine, (C,))
        with self.assertRaises(ValueError):
            decide((replace(a, derived_from=(mix.row,)), b, mix))
        with self.assertRaises(ValueError):
            decide((a, mix, replace(b, permitted=False)))

    def test_context_facts_and_denied_row(self):
        _, (a, b, bridge), reviews = next(case for case in panel() if case[0] == "proven")
        self.assertFalse(decide((a, b, replace(bridge, level=Level.CONTEXT)), reviews).fine)
        denied = decide((a, b, replace(bridge, permitted=False)), reviews)
        self.assertEqual(denied.fine, (C,))
        self.assertIsNone(denied.explanation.observations[-1].evidence)
        self.assertNotIn(bridge.row, denied.explanation.ledger.events)
        x = replace(a, family="one")
        y = replace(a, family="two")
        result = decide((x, y, replace(b, family="two")), reviews)
        self.assertTrue(any("contradictory" in s for s in result.explanation.reasons))
        self.assertFalse(result.fine)
        with self.assertRaises(ValueError):
            decide((a, b), (replace(reviews[0], revision="retired"),))

    def test_scoped_reviews_and_exceptions(self):
        stamp = datetime(2024, 5, 1, tzinfo=timezone.utc)
        rows = tuple(replace(r, family=f, row=replace(r.row, origin=replace(
            r.row.origin, annotated=stamp))) for r, f in zip(map(event, range(3)), ("A", "B", "B")))
        left = Scope("A", "ink", "1", "authored", Kind.RECORDING)
        scope = FamilyReview("review-1", left, replace(left, family="B"), date(2024, 1, 1),
                             date(2024, 12, 31), date(2026, 1, 1), "synthetic fixture",
                             ("study A", "study B"), "distinct generated samples")
        policy = Policy(as_of=date(2025, 1, 1))
        def apply(certificate):
            return decide(rows, policy=policy, scopes=(certificate,))
        self.assertEqual(len(apply(scope).explanation.ledger.independent), 2)
        for changed in (replace(scope, exceptions=tuple(r.row for r in rows[1:])),
                        replace(scope, left=replace(left, field=Kind.ARTIST)),
                        replace(scope, start=date(2024, 6, 1)),
                        replace(scope, left=replace(left, dataset="2"))):
            self.assertFalse(apply(changed).fine)
        with self.assertRaises(ValueError):
            apply(replace(scope, expires=scope.end))

    def test_small_exhaustive_witness_oracle(self):
        rows = tuple(event(i) for i in range(4))
        edges = list(combinations(range(4), 2))
        policy = Policy(support=Support.WITNESSES, fine_minimum=3)
        for mask in range(64):
            approved = {edge for k, edge in enumerate(edges) if mask & (1 << k)}
            proofs = tuple(review(rows[i], rows[j]) for i, j in approved)
            expected = any(set(combinations(triple, 2)) <= approved
                           for triple in combinations(range(4), 3))
            self.assertEqual(bool(decide(rows, proofs, policy=policy).fine), expected)
        last = tuple(review(a, b) for a, b in combinations(rows[1:], 2))
        limited = decide(rows, last, policy=replace(policy, search_budget=1))
        self.assertFalse(limited.fine)
        self.assertIn("bounded witness sufficiency unresolved", limited.explanation.reasons)

    def test_capped_ties_and_duplicate_retrieval(self):
        _, rows, certs = list(panel())[-1]
        self.assertEqual(decide(rows, certs).selected, (A, E))
        self.assertEqual(decide(rows, certs, policy=Policy(support=Support.WITNESSES)).primary, A)
        mirror = replace(rows[-1], row=replace(rows[-1].row, origin=replace(
            rows[-1].row.origin, channel="retrieval two")))
        self.assertFalse(decide((rows[-1], mirror)).explanation.ledger.independent)


class PermissionTests(TestCase):
    def test_denied_veto_is_redacted_and_separate_veto_is_binding(self):
        denied = replace(fact("withheld-label"), permitted=False, veto="withheld-veto")
        for order in permutations((fact(), denied)):
            result = decide(order)
            self.assertEqual(result.primary, A)
            self.assertNotIn("withheld", repr(result))
        veto = ReviewVeto(SONG, "fixture", "identity requires review")
        packet = Evidence(SONG, (fact(), denied), review_veto=veto)
        held = evaluate(report(FIRST), VOCAB, (packet,))[0].genre.automatic
        self.assertEqual(held.status, Status.REVIEW)
        self.assertEqual(held.explanation.review_veto, veto)
        self.assertEqual(decide((denied,), review_veto=veto).status, Status.REVIEW)
        with self.assertRaises(ValueError):
            decide((fact(),), review_veto=replace(veto, subject=ARTIST))
        with self.assertRaises(ValueError):
            correct(held, VOCAB.graph, Correction(SONG, held.taxonomy, "fixture", "choice", A))

    def test_partial_denial_requires_permitted_partial_evidence(self):
        style = fact(target=ARTIST, level=Level.STYLE)
        denied = replace(fact("Hollow", "chalk", ARTIST, Level.PARTIAL), permitted=False)
        permitted = fact("Ribbon", "reed", ARTIST, Level.PARTIAL)
        for policy in (Policy(), Policy.baseline(Method.HIERARCHY)):
            def career(*rows):
                return classify(ARTIST, VOCAB, rows, verified=True, policy=policy)
            self.assertEqual(career(style).level, Level.PARTIAL)
            self.assertEqual(career(style, denied).status, Status.RIGHTS)
            self.assertEqual(career(style, denied, permitted).primary, B)
            whole = fact(target=ARTIST, level=Level.CAREER)
            self.assertEqual(career(whole, denied).level, Level.CAREER)

    def test_independent_manual_assertion_leaves_rights_and_redaction_intact(self):
        denied = replace(fact("withheld-label"), permitted=False)
        left = Scope("A", "ink", "1", "authored", Kind.RECORDING)
        scope = FamilyReview("review-1", left, replace(left, family="B"), date(2024, 1, 1),
                             date(2024, 12, 31), date(2026, 1, 1), "synthetic fixture",
                             ("study A", "study B"), "disjoint samples", (denied.row,))
        result = decide((denied,), scopes=(scope,), policy=Policy(as_of=date(2025, 1, 1)))
        edit = Correction(SONG, result.taxonomy, "fixture", "independent authored choice", E)
        decision = correct(result, VOCAB.graph, edit)
        self.assertEqual(decision.automatic.status, Status.RIGHTS)
        self.assertEqual(decision.effective.primary, E)
        self.assertEqual(decision.effective.level, Level.MANUAL)
        self.assertFalse(decision.effective.explanation.observations)
        self.assertNotIn("withheld-label", repr(decision))
        self.assertEqual(scope.exceptions, (denied.row,))
        self.assertIs(correct(decision.automatic, VOCAB.graph).effective, result)


class FallbackTests(TestCase):
    def test_historical_probe_across_methods(self):
        direct = fact("weave")
        history = fact("Lattice", "chalk", level=Level.HISTORY)
        for method in Method:
            policy = Policy(method=method)
            result = decide((direct, history), policy=policy)
            if method is Method.HIERARCHY:
                self.assertEqual(result.selected, (A, B))
                self.assertEqual(result.level, Level.DIRECT)
            else:
                self.assertEqual(result.level, Level.HISTORY)
                self.assertEqual(result.primary, A)
                self.assertEqual(result.explanation.attempts[0].level, Level.DIRECT)
                for strict in (Policy.baseline(method), replace(policy, fallback=Fallback.STRICT)):
                    self.assertFalse(decide((direct, history), policy=strict).selected)

    def test_incompatible_branch_and_veto(self):
        direct = fact("weave")
        history = fact("Hollow", "chalk", level=Level.HISTORY)
        policy = Policy(method=Method.UNITS)
        self.assertEqual(decide((direct, history), policy=policy).status, Status.REVIEW)
        first = replace(policy, fallback=Fallback.FIRST)
        self.assertEqual(decide((direct, history), policy=first).primary, E)
        self.assertEqual(decide((replace(direct, permitted=False), history)).status, Status.RIGHTS)
        self.assertEqual(decide((replace(direct, veto="identity conflict"), history)).status,
                         Status.REVIEW)

    def test_direct_broad_beats_inherited_precision(self):
        x, y = (fact("weave", s, level=Level.HISTORY) for s in ("chalk", "reed"))
        result = decide((fact(), x, y), (proof(x, y),))
        self.assertEqual(result.primary, A)
        self.assertFalse(result.fallback)

    def test_partial_when_breadth_missing(self):
        style = fact(target=ARTIST, level=Level.STYLE)
        result = classify(ARTIST, VOCAB, (style,), verified=True, complete=True)
        self.assertEqual(result.level, Level.PARTIAL)
        self.assertFalse(result.complete)
        self.assertIn("independent pair", result.explanation.attempts[1].reason)


class ProjectionTests(TestCase):
    def setUp(self):
        nodes = tuple(Concept(g, Term(g.key), SOURCE) for g in (A, B, C, D, E, F))
        edges = tuple(Edge(x, y, EdgeType.PARENT, SOURCE)
                      for x, y in ((D, C), (C, A), (D, A), (D, B), (D, E)))
        self.graph = Taxonomy("irregular", nodes, edges)
        self.cuts = Projection("cut-2", "irregular", (A, B), (C,), (D, F), "test")
        self.vocab = Vocabulary("irregular", self.graph, tuple(
            replace(rule, taxonomy="irregular") for rule in VOCAB.rules))

    def test_diamond_shortcut_missing_branch_and_isolate(self):
        index = self.cuts.bind(self.graph)
        self.assertEqual(index[D, "broad"], ((A, B), True))
        self.assertEqual(index[D, "intermediate"], ((C,), True))
        self.assertEqual(index[F, "broad"], ((), True))
        self.assertEqual(index[A, "fine"], ((), True))
        policy = Policy(projection=self.cuts)
        def answer(raw):
            return classify(SONG, self.vocab, (fact(raw),), verified=True, policy=policy)
        self.assertEqual(answer("Amber weave").intermediate, (C,))
        self.assertFalse(answer("Hollow").selected)
        self.assertFalse(answer("Hollow step").selected)
        self.assertFalse(answer("Lattice").fine)
        edit = Correction(SONG, "irregular", "fixture", "projection", F, "cut-2")
        result = correct(answer("Lattice"), self.graph, edit).effective
        self.assertEqual(result.fine, (F,))
        self.assertFalse(result.broad)
        with self.assertRaises(ValueError):
            correct(answer("Lattice"), self.graph, replace(edit, projection="stale"))

    def test_invalid_cuts_and_stale_reference(self):
        for cuts in (replace(self.cuts, taxonomy="old"), replace(self.cuts, broad=(Genre("z"),)),
                     replace(self.cuts, broad=(D,), fine=(A,))):
            with self.assertRaises(ValueError):
                cuts.bind(self.graph)
        ref = Reference("x", Split.SYNTHETIC, SONG, ("one",), projection="stale")
        with self.assertRaises(ValueError):
            compare((ref,), Split.SYNTHETIC, {"x": {"x": decide(())}}, VOCAB.graph,
                    tested_families=("ink",))

    def test_nested_shortcut_and_missing_coverage_metrics(self):
        nested = replace(self.cuts, version="nested", broad=(A, B, C), intermediate=())
        self.assertEqual(nested.bind(self.graph)[D, "broad"], ((B, C), True))
        policy = Policy(projection=self.cuts, fine_minimum=1)
        result = classify(SONG, self.vocab, (fact("Hollow step"),), verified=True, policy=policy)
        ref = Reference("x", Split.SYNTHETIC, SONG, ("one",), fine=(F,), citations=("test",),
                        families=("intent",), identity_review="specified", adjudication="authored",
                        projection="cut-2", taxonomy="irregular")
        stats = compare((ref,), Split.SYNTHETIC, {"x": {"x": result}}, self.graph,
                        projection=self.cuts, tested_families=("ink",))["x"]
        self.assertEqual(stats["projection_coverage"]["broad"].value, 0)
        self.assertEqual(stats["missing_judgments"]["broad"], 1)
        self.assertIsNone(stats["broad"]["top"].value)
        self.assertEqual(stats["fine"]["top"].value, 1)

    def test_unknown_branch_fallback(self):
        rows = (fact("Hollow step"), fact("Lattice", "chalk", level=Level.HISTORY))
        result = classify(SONG, self.vocab, rows, verified=True, policy=Policy(projection=self.cuts))
        self.assertEqual(result.status, Status.REVIEW)


class MetricTests(TestCase):
    def test_gains_require_common_label(self):
        x, y = fact(), fact("Hollow", "chalk")
        single = decide((x,))
        different = decide((x, y), (proof(x, y),))
        self.assertEqual(label_gains(single, different), (False, False, True))
        z = fact(source="chalk")
        self.assertEqual(label_gains(single, decide((x, z), (proof(x, z),))), (True, True, False))
        self.assertIsNone(label_gains(different, single))

    def test_disagreement_needs_positive_proof(self):
        a, b = fact(), fact("Hollow", "chalk")
        for expected, other in (("unknown", b), ("shared", replace(b, row=replace(
                b.row, origin=replace(b.row.origin, lineage="ink"))))):
            stats = disagreement((decide((a, other)),), VOCAB.graph)
            self.assertEqual(stats[expected], 1)
            self.assertIsNone(stats["disjoint"].value)
        possible = tuple(replace(x, family="imports") for x in (a, b))
        self.assertEqual(disagreement((decide(possible),), VOCAB.graph)["possible"], 1)
        self.assertEqual(disagreement((decide((a, b), (proof(a, b),)),),
                                      VOCAB.graph)["disjoint"].value, 1)

    def test_membership_fast_path_and_exceptions(self):
        population = report(FIRST, LIVE)
        one, two = population.links
        artist = replace(ARTIST, value="another")
        clean = replace(population, links=(one, replace(two, artist=artist,
                                                        decision=replace(two.decision, ranked=()))))
        index = membership_index(clean)
        for a in index:
            self.assertEqual(index[a].assess(a), clean.assess(a))
        for owner in (None, artist, replace(artist, namespace="foreign")):
            uncertain = replace(population, links=(one, replace(two, artist=owner)))
            self.assertFalse(membership_index(uncertain))
            self.assertEqual(evaluate(uncertain, VOCAB)[0].assessment, uncertain.assess(ARTIST))
