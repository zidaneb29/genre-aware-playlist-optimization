import unittest
from itertools import permutations
from random import Random

from backend.application.ingestion import SyntheticReader, ingest
from backend.application.execution import Simulator, Status
from backend.domain import Key, Move, Revision, plan, validate
from benchmark import fixture


class Planning(unittest.TestCase):
    def test_protected_intervals(self):
        track = dict(kind="track", title="T", availability="available", catalog="x",
                     artists=[dict(name="A", identity="a")])
        row = dict(local=False, item=track)
        protected = [None, *(track | dict(kind=k) for k in
                            ("episode", "audiobook", "chapter", "unknown")),
                     track | dict(availability="restricted"), track | dict(availability="unavailable")]
        for item in protected:
            rows = [row, row, dict(local=False, item=item), row, row]
            s = ingest(SyntheticReader(Revision("source", "1"), rows))
            a, b, fixed, c, d = s.keys
            self.assertTrue(s.slots[0].item.music_candidate)
            self.assertFalse(s.slots[2].item.music_candidate)
            self.assertEqual(s.slots[2].item.non_music, item is not None and
                             item["kind"] in ("episode", "audiobook", "chapter"))
            p = plan(s, (b, a, fixed, d, c))
            order = s.keys
            for move in p.moves:
                order = move.apply(order)
                self.assertEqual(order[2], fixed)
            w = Simulator(s)
            self.assertEqual(w.execute(p, w.confirm(p)).status, Status.COMPLETE)
            for target in [(a, fixed, b, c, d), (d, b, fixed, c, a)]:
                self.assertEqual(validate(s, target), target)
                with self.assertRaisesRegex(ValueError, "protected"):
                    plan(s, target)

    def test_greedy_baseline(self):
        s = ingest(fixture(5))
        target = tuple(s.keys[i] for i in (2, 1, 4, 3, 0))
        self.assertEqual(plan(s, target).count, 4)
        witness = Move(0, 2, 4).apply(s.keys)
        self.assertEqual(Move(1, 2, 5).apply(witness), target)

    def test_gaps(self):
        original = tuple("abcdef")
        for args, result in [((1, 2, 6), "adefbc"), ((1, 2, 5), "adebcf"),
                             ((3, 2, 0), "deabcf"), ((3, 2, 1), "adebcf"),
                             ((1, 2, 1), "abcdef"), ((1, 2, 3), "abcdef"),
                             ((0, 6, 6), "abcdef")]:
            self.assertEqual(Move(*args).apply(original), tuple(result))

    def test_invalid_moves(self):
        for args in [(False, 1, 2), (0, True, 2), (1, 1, False), (1., 1, 3),
                     (-1, 1, 0), (1, 0, 2), (0, 2, 1), (2, 2, 0),
                     (0, 1, -1), (0, 1, 4)]:
            with self.assertRaises(ValueError):
                Move(*args).apply((0, 1, 2))

    def test_invalid_target(self):
        s = ingest(fixture(2))
        a, b = s.keys
        for target in [(a,), (a, b, a), (a, a), (a, 0), (a, Key(s.revision, 2)),
                       (a, Key(Revision("other", s.revision.version), 1)),
                       (a, Key(Revision("benchmark", "v2"), 1))]:
            with self.assertRaises(ValueError):
                validate(s, target)
        with self.assertRaises(ValueError):
            Key(s.revision, True)

    def test_every_permutation(self):
        count = 0
        for n in range(7):
            s = ingest(fixture(n))
            original = s.keys
            for target in permutations(original):
                draft = list(target)
                p = plan(s, draft)
                self.assertEqual(p, plan(s, target))
                order = list(original)
                for move in p.moves:
                    a, length = move.range_start, move.range_length
                    block = order[a:a + length]
                    del order[a:a + length]
                    self.assertLess(move.insert_before, a)
                    order[move.insert_before:move.insert_before] = block
                self.assertEqual(tuple(order), target)
                self.assertCountEqual(order, original)
                self.assertEqual(tuple(draft), target)
                self.assertEqual(s.keys, original)
                count += 1
        self.assertEqual(count, 874)

    def test_sizes(self):
        for n in (0, 1, 100, 101, 10000):
            s = ingest(fixture(n))
            self.assertEqual(len(set(s.keys)), n)
            target = s.keys[n//2:] + s.keys[:n//2]
            p = plan(s, target)
            self.assertEqual(p.count, int(n > 1))
            if p.moves:
                self.assertEqual(p.moves[0].apply(s.keys), target)

    def test_shuffle(self):
        s = ingest(fixture(503))
        draft = list(s.keys)
        Random(17).shuffle(draft)
        p = plan(s, draft)
        draft.clear()
        self.assertEqual(p, plan(s, p.target))
        self.assertEqual(set(p.target), set(s.keys))
