import unittest
from dataclasses import FrozenInstanceError, replace
from unittest.mock import Mock

from backend.application.ingestion import (
    Cursor, MalformedSlot, ReadFailure, SyntheticReader, VirtualClock, ingest, retry,
)
from backend.domain import Revision, plan, validate
from benchmark import fixture

REV = Revision("test", "one")
TRACK = dict(kind="track", title="T", availability="available",
             artists=[dict(name="First"), dict(name="Guest", identity="g")])
LOCAL = dict(local=True, item=TRACK)


class PopulationTests(unittest.TestCase):
    def test_sparse_locals(self):
        sparse = dict(kind="track", availability="available", artists=[])
        rows = [LOCAL, dict(local=False, item=TRACK | dict(catalog="c"))]
        for fields in ({}, dict(title=None), dict(title=""), dict(title="  ")):
            rows.append(dict(local=True, item=sparse | fields))
        rows.append(rows[2])
        s = ingest(SyntheticReader(REV, rows))
        self.assertEqual([o.item.title for o in s.slots[2:]], [None, None, "", "  ", None])
        self.assertEqual(s.slots[2].item.artists, ())
        self.assertNotEqual(s.keys[2], s.keys[-1])
        self.assertTrue(all(o.item.movable and not o.item.music_candidate for o in s.slots))
        self.assertTrue(plan(s, s.keys[::-1]).moves)
        for bad in [dict(local=False, item=sparse), dict(local=True, item=sparse | dict(title=[])),
                    dict(local=True, item=sparse | dict(artists=[dict(name="")]))]:
            with self.assertRaises(MalformedSlot):
                ingest(SyntheticReader(REV, rows + [bad]))

    def test_content_identity(self):
        one = ingest(SyntheticReader(REV, [LOCAL, LOCAL]))
        same = ingest(SyntheticReader(REV, [LOCAL, LOCAL]))
        changed = ingest(SyntheticReader(REV, [LOCAL, LOCAL | dict(item=TRACK | dict(title="Y"))]))
        self.assertEqual(one.keys, same.keys)
        self.assertNotEqual(one.keys[0], changed.keys[0])
        with self.assertRaisesRegex(ValueError, "content"):
            validate(changed, one.keys)
        with self.assertRaises(ValueError):
            replace(one, slots=(one.slots[0], changed.slots[1]))

    def test_mixed(self):
        rows = [LOCAL, LOCAL, dict(local=False, item=None)]
        for change in [dict(kind="episode"), dict(kind="other"), {},
                       dict(catalog="c", availability="restricted"),
                       dict(catalog="c", availability="unavailable")]:
            rows.append(dict(local=False, item=TRACK | change))
        s = ingest(SyntheticReader(REV, rows))
        self.assertEqual([k.index for k in s.keys], list(range(8)))
        self.assertEqual(len(set(s.keys)), 8)
        self.assertEqual(s.slots[0].item, s.slots[1].item)
        self.assertEqual([o.item.supported for o in s.slots],
                         [True, True, False, False, False, False, True, True])
        self.assertEqual(s.slots[2].item.kind, "null")
        self.assertEqual(validate(s, s.keys), s.keys)
        for row in rows[2:]:
            preview = ingest(SyntheticReader(REV, [LOCAL, row]))
            with self.assertRaisesRegex(ValueError, "preview only"):
                plan(preview, preview.keys[::-1])

    def test_nested_immutability(self):
        credits = [dict(name="First"), dict(name="Guest", identity="g")]
        row = dict(local=False, added="2026-01-01T01:02:03Z",
                   item=TRACK | dict(catalog="x", recording="r", artists=credits))
        s = ingest(SyntheticReader(REV, [row]))
        credits[0]["name"] = "Changed"
        item = s.slots[0].item
        self.assertEqual([c.name for c in item.artists], ["First", "Guest"])
        self.assertIsNone(item.artists[0].identity)
        self.assertEqual(item.recording, "r")
        with self.assertRaises(FrozenInstanceError):
            item.artists[0].name = "Different"
        for obj, change in [(item, dict(artists=[])), (s, dict(slots=[])),
                            (s, dict(slots=s.slots * 2)), (REV, dict(source=" "))]:
            with self.assertRaises(ValueError):
                replace(obj, **change)

    def test_local_duplicates(self):
        s = ingest(SyntheticReader(REV, [LOCAL, LOCAL]))
        self.assertEqual(plan(s, s.keys[::-1]).count, 1)

    def test_malformed_position(self):
        bad = [None, {}, dict(item=TRACK), dict(local=1, item=TRACK),
               dict(local=True, item=None), dict(local=True, item="x"),
               dict(local=True, item={}), LOCAL | dict(extra=True)]
        bad.extend(LOCAL | dict(added=t) for t in
                   [False, "2020", "2026-02-30T00:00:00Z", "2026-01-01T10:00:00"])
        bad.extend(dict(local=True, item=TRACK | change) for change in [
            dict(kind="episode"), dict(kind="null"), dict(catalog="id"),
            dict(title=False), dict(recording=[]), dict(availability=True),
            dict(artists=None), dict(artists=[{}]), dict(artists=[dict(name=1)]),
            dict(artists=[dict(name="x", identity=False)])])
        for row in bad:
            with self.subTest(row=row), self.assertRaises(MalformedSlot) as caught:
                ingest(SyntheticReader(REV, [LOCAL] * 100 + [row, LOCAL]))
            self.assertEqual(caught.exception.index, 100)


class Pages(unittest.TestCase):
    def test_contract(self):
        reader = fixture(201)
        reader.page = Mock(wraps=reader.page)
        ingest(reader)
        self.assertEqual([call.args[0] for call in reader.page.call_args_list],
                         [Cursor(reader.current, i) for i in (0, 100, 200)])
        with self.assertRaises(ValueError):
            reader.page(Cursor(REV, 100))

    def test_corrupt_pages(self):
        for page_number, change in [
            (0, dict(offset=False)), (0, dict(total=True)), (0, dict(total=-1)),
            (0, dict(total=100001)), (0, dict(items=())), (0, dict(items=[])),
            (0, dict(items=[LOCAL] * 101)), (0, dict(next=None)),
            (0, dict(next="arbitrary")), (0, dict(next=Cursor(REV, 200))),
            (0, dict(next=Cursor(Revision("x", "y"), 100))),
            (1, dict(offset=99)), (1, dict(offset=101)), (1, dict(total=202)),
            (1, dict(next=Cursor(REV, 100))), (1, dict(items=[LOCAL] * 99)),
            (2, dict(items=[])), (2, dict(next=Cursor(REV, 300)))]:
            reader = SyntheticReader(REV, [LOCAL] * 201)
            original = reader.page
            reader.page = lambda c: original(c) | (change if c.offset == page_number * 100 else {})
            with self.subTest(page=page_number, fields=list(change)), self.assertRaises(ValueError):
                ingest(reader)

    def test_missing_and_drift(self):
        for invalid in [None, {}, dict(items=[], total=101, offset=100)]:
            reader = fixture(101)
            reader.page = Mock(side_effect=[reader.page(Cursor(reader.current, 0)), invalid])
            with self.assertRaises(ValueError):
                ingest(reader)
        reader = fixture(101)
        reader.revision = Mock(side_effect=[reader.current, REV])
        with self.assertRaisesRegex(ValueError, "drift"):
            ingest(reader)


class Retries(unittest.TestCase):
    def test_clock_boundaries(self):
        action = Mock(return_value=1)
        with self.assertRaisesRegex(ReadFailure, "budget"):
            retry(action, VirtualClock(21), 0)
        action.assert_not_called()
        self.assertEqual(retry(action, VirtualClock(20), 0), 1)
        clock = VirtualClock(19)
        self.assertIsNone(retry(lambda: clock.advance(1), clock, 0))
        with self.assertRaisesRegex(ReadFailure, "budget"):
            retry(lambda: clock.advance(1), clock, 0)

    def test_individual(self):
        for delay in (0, 9, 10):
            clock = VirtualClock()
            self.assertEqual(retry(Mock(side_effect=[ReadFailure("throttle", delay), 3]),
                                   clock, 0), 3)
            self.assertEqual(clock.seconds, delay)
        for delay in (None, False, "2", -1, 11, 999999999, 2.5):
            clock = VirtualClock()
            with self.assertRaisesRegex(ReadFailure, "delay"):
                retry(Mock(side_effect=ReadFailure("throttle", delay)), clock, 0)
            self.assertEqual(clock.seconds, 0)

    def test_attempts(self):
        for failures in (2, 3, 4):
            action = Mock(side_effect=[ReadFailure("transient")] * failures + [1])
            clock = VirtualClock()
            if failures == 4:
                with self.assertRaisesRegex(ReadFailure, "attempts"):
                    retry(action, clock, 0)
            else:
                self.assertEqual(retry(action, clock, 0), 1)
            self.assertEqual(action.call_count, min(4, failures + 1))
            self.assertEqual(clock.seconds, min(3, failures))

    def test_elapsed_across_calls(self):
        for extra in (0, 1, 2):
            clock = VirtualClock()
            reader = fixture(1)
            reader.revision = Mock(side_effect=[ReadFailure("throttle", 10), reader.current,
                                                ReadFailure("throttle", extra), reader.current])
            reader.page = Mock(side_effect=[ReadFailure("throttle", 9),
                                            reader.page(Cursor(reader.current, 0))])
            if extra == 2:
                with self.assertRaisesRegex(ReadFailure, "budget"):
                    ingest(reader, clock)
                self.assertEqual(clock.seconds, 19)
            else:
                ingest(reader, clock)
                self.assertEqual(clock.seconds, 19 + extra)

    def test_terminal(self):
        for reason in ("quota", "authorization", "permission", "unknown"):
            reader = fixture(1)
            reader.page = Mock(side_effect=ReadFailure(reason, 1))
            with self.assertRaisesRegex(ReadFailure, reason):
                ingest(reader)
            reader.page.assert_called_once()
