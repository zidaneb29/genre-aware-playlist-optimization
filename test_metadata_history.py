from contextlib import closing
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from backend.metadata.evidence import bundles, possibly_dependent
from backend.metadata.history import History, Status, LIMIT
from backend.metadata.model import Identity, Kind
from metadata_eval import fixture


class Historical(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory(dir="research")
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "fixture #1.sqlite"
        self.reader = History(self.path, True)
        self.subject = Identity(Kind.RECORDING, "mbid", "11111111-1111-4111-8111-111111111111")
        self.group = "22222222-2222-4222-8222-222222222222"
        fixture(self.path)

    def run_sql(self, sql, args=()):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(sql, args)

    def add(self, line=2, group=None, payload='["Cloud---Silver"]', src=1):
        self.run_sql("INSERT INTO obs VALUES(?,?,?,?,?)",
                     (src, line, self.subject.value, group or self.group, payload))

    def test_states_and_no_creation(self):
        missing = self.path.with_name("absent.sqlite")
        self.assertIs(History().lookup(None).status, Status.DISABLED)
        self.assertIs(History(missing).lookup(self.subject).status, Status.RESTRICTED)
        self.assertIs(History(missing, True).lookup(self.subject).status, Status.MISSING)
        self.assertFalse(missing.exists())
        self.assertIs(self.reader.lookup(None).status, Status.UNSUPPORTED)
        other = replace(self.subject, kind=Kind.WORK)
        self.assertIs(self.reader.lookup(other).status, Status.UNSUPPORTED)
        self.assertIs(self.reader.lookup(self.subject).status, Status.EMPTY)
        with patch("sqlite3.connect", side_effect=sqlite3.OperationalError("unavailable")):
            self.assertIs(self.reader.lookup(self.subject).status, Status.ERROR)

    def test_readonly_parameter_binding_and_context(self):
        self.add(4)
        self.add(2, self.group.replace("2", "3"), '["A","A","quote \\\" ?"]')
        before = self.path.read_bytes()
        observed = datetime(2026, 1, 1, tzinfo=UTC)
        connect = sqlite3.connect
        statements = []

        class Spy(sqlite3.Connection):
            def execute(self, sql, args=()):
                statements.append((sql, args))
                return super().execute(sql, args)

        with patch("sqlite3.connect", side_effect=lambda *a, **kw: connect(*a, **kw, factory=Spy)) as call:
            result = self.reader.lookup(self.subject, observed)
            self.assertIn("mode=ro", call.call_args.args[0])
            self.assertTrue(call.call_args.kwargs["uri"])
        self.assertTrue(any("rec=?" in sql and args[0] == self.subject.value for sql, args in statements))
        self.assertEqual(before, self.path.read_bytes())
        self.assertIs(result.status, Status.FOUND)
        rows = result.annotations
        self.assertEqual([r.origin.line for r in rows], [2, 2, 2, 4])
        self.assertEqual(len({r.group for r in rows}), 2)
        self.assertEqual(rows[-1].path, ("Cloud", "Silver"))
        self.assertEqual(rows[-1].origin.observed, observed)
        self.assertEqual(rows[0].origin.license, "CC BY-NC-SA 4.0")
        self.assertTrue(all(r.direct and r.subject == self.subject for r in rows))
        self.assertEqual(len(set(rows)), 4)

    def test_dependent_channels(self):
        self.add()
        row, = self.reader.lookup(self.subject).annotations
        copy = replace(row, origin=replace(row.origin, channel="possible import"))
        self.assertEqual(bundles((row, copy, row)), ((row, copy),))
        self.assertTrue(possibly_dependent(row, copy))
        unknown = replace(row, origin=replace(row.origin, lineage=None))
        self.assertTrue(possibly_dependent(row, unknown))
        tagged = replace(row, origin=replace(row.origin, event="event-1"))
        imported = replace(copy, origin=replace(copy.origin, event="event-1", lineage="other"))
        self.assertTrue(possibly_dependent(tagged, imported))
        inherited = replace(row, level=Kind.RELEASE)
        self.assertFalse(inherited.direct)
        self.assertEqual(len(bundles((row, inherited))), 2)

    def test_generation_validation(self):
        self.run_sql("UPDATE source SET md5='wrong' WHERE id=1")
        self.assertIs(self.reader.lookup(self.subject).status, Status.INVALID)
        self.run_sql("DROP TABLE source")
        self.assertIs(self.reader.lookup(self.subject).status, Status.INVALID)
        self.path.write_bytes(b"not a database" * 100)
        self.assertIs(self.reader.lookup(self.subject).status, Status.INVALID)

    def test_orphans_and_malformed_rows_fail_closed(self):
        self.add()
        for kwargs in (dict(src=99), dict(group="bad"), dict(payload="[]"), dict(payload="null"),
                       dict(payload='["bad---"]'), dict(payload="[true]"), dict(payload="{")):
            self.add(3, **kwargs)
            read = self.reader.lookup(self.subject)
            self.assertIs(read.status, Status.MALFORMED)
            self.assertEqual(read.annotations, ())
            self.run_sql("DELETE FROM obs WHERE line=3")

    def test_bounded_lookup(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executemany("INSERT INTO obs VALUES(1,?,?,?,?)",
                           [(n+2, self.subject.value, self.group, '["A"]') for n in range(LIMIT+1)])
        self.assertIs(self.reader.lookup(self.subject).status, Status.OVERFLOW)
