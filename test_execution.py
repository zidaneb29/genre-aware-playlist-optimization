import unittest
from dataclasses import replace

from backend.application.execution import Fault, Finding, Simulator, Status
from backend.application.ingestion import ingest
from backend.domain import Move, plan
from benchmark import fixture


class Execution(unittest.TestCase):
    def test_unexpected_before_and_between(self):
        for step in (0, 1):
            w = Simulator(self.source)

            def fail(i):
                if i == step:
                    raise RuntimeError("private diagnostic")

            token = w.confirm(self.p)
            with self.assertRaises(RuntimeError):
                w.execute(self.p, token, inject=fail)
            stop = w.stopped
            self.assertEqual(stop.status, Status.FAILED)
            self.assertEqual(stop.error_type, "RuntimeError")
            self.assertNotIn("private diagnostic", repr(stop))
            self.assertEqual(stop.verified, step)
            self.assertEqual(stop.last, w.observe())
            self.assertEqual(stop.expected, self.p.moves[step].apply(stop.last.order))
            with self.assertRaises(ValueError):
                w.confirm(self.p)
            with self.assertRaises(ValueError):
                w.execute(self.p, token)
            self.assertEqual(w.attempts, step)
            self.assertEqual(w.reconcile()[0], Finding.NOT_APPLIED)

    def test_exception_after_application(self):
        class BrokenVerification(Simulator):
            broken = True

            def observe(self):
                if self.attempts == 2 and self.broken:
                    self.broken = False
                    raise PermissionError("observation failed")
                return super().observe()

        w = BrokenVerification(self.source)
        with self.assertRaises(PermissionError):
            w.execute(self.p, w.confirm(self.p))
        self.assertEqual(w.stopped.status, Status.UNCERTAIN)
        self.assertEqual(w.stopped.verified, 1)
        self.assertEqual(w.stopped.expected, w.observe().order)
        with self.assertRaises(ValueError):
            w.confirm(self.p)
        self.assertEqual(w.reconcile()[0], Finding.APPLIED)
        self.assertEqual(w.attempts, 2)

    def test_freshness(self):
        for move in (None, Move(0, 1, 3)):
            w = Simulator(self.source)
            w.external(move)
            with self.assertRaisesRegex(ValueError, "stale"):
                w.confirm(self.p)
        w = Simulator(self.source)
        w.identifiable = False
        with self.assertRaises(ValueError):
            w.confirm(self.p)
        for p in (self.p, plan(self.source, self.source.keys)):
            w = Simulator(self.source)
            w.execute(p, w.confirm(p))
            with self.assertRaisesRegex(ValueError, "completed"):
                w.confirm(p)

    def test_reconfirmation(self):
        w = self.writer
        old = w.confirm(self.p)
        w.confirm(self.p)
        with self.assertRaises(ValueError):
            w.execute(self.p, old)
        self.assertEqual(w.attempts, 0)

    def test_version_collision(self):
        revision = replace(self.source.revision, version="sim-1")
        s = self.source.from_items(revision, [o.item for o in self.source.slots])
        p = plan(s, s.keys[::-1])
        w = Simulator(s)
        self.assertEqual(w.execute(p, w.confirm(p)).status, Status.COMPLETE)

    def setUp(self):
        self.source = ingest(fixture(5))
        self.p = plan(self.source, self.source.keys[::-1])
        self.writer = Simulator(self.source)

    def test_success(self):
        for n in (0, 1, 5, 101, 10000):
            s = ingest(fixture(n))
            p = plan(s, s.keys[1:] + s.keys[:1])
            w = Simulator(s)
            result = w.execute(p, w.confirm(p))
            self.assertEqual(result.status, Status.COMPLETE)
            self.assertEqual(result.verified, p.count)
            self.assertEqual(w.observe().order, p.target)

    def test_confirmation(self):
        w, p = self.writer, self.p
        with self.assertRaises(ValueError):
            w.execute(p, None)
        with self.assertRaises(ValueError):
            w.confirm(replace(p, moves=()))
        other = plan(self.source, self.source.keys)
        token = w.confirm(p)
        with self.assertRaises(ValueError):
            w.execute(other, token)
        with self.assertRaises(ValueError):
            w.execute(p, token)
        with self.assertRaises(ValueError):
            w.execute(p, Simulator(self.source).confirm(p))
        self.assertEqual(w.attempts, 0)

    def test_external_before(self):
        for move in (None, Move(0, 1, 5)):
            w = Simulator(self.source)
            token = w.confirm(self.p)
            w.external(move)
            result = w.execute(self.p, token)
            self.assertEqual(result.status, Status.CONFLICT)
            self.assertEqual(w.attempts, 0)
            finding, fresh = w.reconcile()
            self.assertEqual(finding, Finding.DIVERGENT)
            self.assertNotEqual(fresh.revision, self.source.revision)
            with self.assertRaises(ValueError):
                w.confirm(self.p)

    def test_external_between(self):
        w = self.writer

        def check():
            if w.attempts == 1:
                w.external(Move(0, 1, 3))
            return False

        result = w.execute(self.p, w.confirm(self.p), cancelled=check)
        self.assertEqual(result.status, Status.CONFLICT)
        self.assertEqual(result.verified, 1)
        self.assertEqual(w.attempts, 1)

    def test_cancel(self):
        for step in (0, 2):
            w = Simulator(self.source)
            result = w.execute(self.p, w.confirm(self.p), cancelled=lambda: w.attempts == step)
            self.assertEqual(result.status, Status.CANCELLED)
            self.assertEqual(result.verified, step)
            self.assertEqual(w.attempts, step)
            self.assertEqual(w.observe(), result.last)

    def test_fault_matrix(self):
        for fault, status, finding in [
            (Fault.BEFORE_TIMEOUT, Status.UNCERTAIN, Finding.NOT_APPLIED),
            (Fault.AFTER_TIMEOUT, Status.UNCERTAIN, Finding.APPLIED),
            (Fault.BAD_RECEIPT, Status.UNCERTAIN, Finding.APPLIED),
            (Fault.INTERRUPT, Status.UNCERTAIN, Finding.APPLIED),
            (Fault.RACE, Status.CONFLICT, Finding.DIVERGENT),
            (Fault.WRONG_ORDER, Status.CONFLICT, Finding.DIVERGENT),
            (Fault.PERMISSION, Status.BLOCKED, Finding.NOT_APPLIED),
            (Fault.THROTTLE, Status.BLOCKED, Finding.NOT_APPLIED),
            (Fault.QUOTA, Status.BLOCKED, Finding.NOT_APPLIED),
        ]:
            with self.subTest(fault=fault):
                w = Simulator(self.source)
                token = w.confirm(self.p)
                result = w.execute(self.p, token, inject=lambda i: fault if i == 1 else None)
                self.assertEqual(result.status, status)
                self.assertEqual(result.reason, fault)
                self.assertEqual(result.verified, 1)
                self.assertEqual(w.attempts, 2)
                with self.assertRaises(ValueError):
                    w.confirm(self.p)
                actual, fresh = w.reconcile()
                self.assertEqual(actual, finding)
                self.assertEqual(w.attempts, 2)
                with self.assertRaises(ValueError):
                    w.execute(self.p, token)
                reviewed = plan(fresh, fresh.keys[::-1])
                self.assertEqual(w.execute(reviewed, w.confirm(reviewed)).status, Status.COMPLETE)

    def test_ambiguous_duplicates(self):
        w = self.writer
        w.execute(self.p, w.confirm(self.p), inject=lambda i: Fault.AFTER_TIMEOUT)
        w.identifiable = False
        self.assertEqual(w.reconcile(), (Finding.UNKNOWN, None))
        with self.assertRaises(ValueError):
            w.confirm(self.p)
        self.assertEqual(w.attempts, 1)

    def test_later_drift(self):
        w = self.writer
        w.execute(self.p, w.confirm(self.p), inject=lambda i: Fault.AFTER_TIMEOUT)
        w.external()
        self.assertEqual(w.reconcile()[0], Finding.DIVERGENT)

    def test_external_exact_match_is_not_proof(self):
        w = self.writer
        w.execute(self.p, w.confirm(self.p), inject=lambda i: Fault.BEFORE_TIMEOUT)
        w.external(self.p.moves[0])
        self.assertEqual(w.reconcile()[0], Finding.DIVERGENT)

    def test_interruption_between_moves(self):
        w = self.writer

        def check():
            if w.attempts:
                raise KeyboardInterrupt
            return False

        result = w.execute(self.p, w.confirm(self.p), cancelled=check)
        self.assertEqual(result.status, Status.UNCERTAIN)
        self.assertEqual(result.verified, 1)
        self.assertEqual(w.attempts, 1)
        with self.assertRaises(ValueError):
            w.confirm(self.p)
