"""Single-session synthetic writer. All occurrence labels are simulator evidence."""
from dataclasses import dataclass
from enum import StrEnum, auto
from typing import Callable

from backend.domain import (Move, Order, Plan, Revision, Snapshot,
                            plan, require)


class Status(StrEnum):
    COMPLETE = auto()
    CANCELLED = auto()
    CONFLICT = auto()
    UNCERTAIN = auto()
    BLOCKED = auto()
    FAILED = auto()


class _Rejected(Exception):
    """Explicit simulator refusal before application."""


class _Unconfirmed(Exception):
    """Simulated loss of acknowledgement."""


class Finding(StrEnum):
    APPLIED = auto()
    NOT_APPLIED = auto()
    DIVERGENT = auto()
    UNKNOWN = auto()


class Fault(StrEnum):
    BEFORE_TIMEOUT = auto()
    AFTER_TIMEOUT = auto()
    INTERRUPT = auto()
    BAD_RECEIPT = auto()
    WRONG_ORDER = auto()
    RACE = auto()
    PERMISSION = auto()
    THROTTLE = auto()
    QUOTA = auto()


@dataclass(frozen=True, slots=True)
class State:
    revision: Revision
    order: Order


@dataclass(frozen=True, slots=True)
class Result:
    status: Status
    verified: int
    last: State
    expected: Order | None = None
    reason: Fault | None = None
    error_type: str | None = None


@dataclass(frozen=True, slots=True)
class Confirmation:
    proposal: Plan


class Simulator:
    def __init__(self, source: Snapshot):
        self._source = source
        self._state = State(source.revision, source.keys)
        self._initial_version = source.revision.version
        self._serial = 0
        self._verified_serial = 0
        self._last_was_ours = False
        self._pending: Confirmation | None = None
        self._stopped: Result | None = None
        self._busy = False
        self._complete = False
        self.attempts = 0
        self.identifiable = True

    def observe(self) -> State:
        return self._state

    @property
    def stopped(self) -> Result | None:
        return self._stopped

    def _change(self, order: Order, *, ours: bool) -> None:
        self._serial += 1
        old = self._state.revision
        version = f"sim-{self._serial}"
        if version == self._initial_version:
            version += "-next"
        self._state = State(Revision(old.source, version), order)
        self._last_was_ours = ours

    def external(self, move: Move | None = None) -> None:
        order = self._state.order
        self._change(move.apply(order) if move else order, ours=False)

    def confirm(self, proposal: Plan) -> Confirmation:
        require(not self._complete, "completed session requires a new snapshot and simulator")
        require(not self._busy and self._stopped is None, "reconcile before confirmation")
        self._pending = None
        require(type(proposal) is Plan and type(proposal.source) is Snapshot
                and proposal.source == self._source, "invalid plan source")
        checked = plan(self._source, proposal.target)
        require(proposal == checked, "invalid plan")
        require(self.identifiable and self.observe() == State(self._source.revision, self._source.keys),
                "stale or unidentifiable source: review a fresh snapshot")
        self._pending = Confirmation(checked)
        return self._pending

    def _write(self, move: Move, fault: Fault | None) -> Revision:
        self.attempts += 1
        if fault in (Fault.PERMISSION, Fault.THROTTLE, Fault.QUOTA):
            raise _Rejected
        if fault == Fault.BEFORE_TIMEOUT:
            raise _Unconfirmed
        if fault == Fault.RACE:
            self.external()
        order = self._state.order
        self._change(order if fault == Fault.WRONG_ORDER else move.apply(order), ours=True)
        if fault == Fault.AFTER_TIMEOUT:
            raise _Unconfirmed
        if fault == Fault.INTERRUPT:
            raise _Unconfirmed
        if fault == Fault.BAD_RECEIPT:
            return self._source.revision
        return self._state.revision

    def execute(self, proposal: Plan, confirmation: Confirmation | None, *,
                cancelled: Callable[[], bool] = lambda: False,
                inject: Callable[[int], Fault | None] = lambda step: None) -> Result:
        token, self._pending = self._pending, None
        require(token is not None and token is confirmation and type(proposal) is Plan
                and proposal == token.proposal,
                "fresh confirmation required")
        self._busy = True
        try:
            result = self._run(token.proposal, cancelled, inject)
            if result.status == Status.COMPLETE:
                self._complete = True
            else:
                self._stopped = result
            return result
        finally:
            self._busy = False

    def _run(self, proposal: Plan, cancelled: Callable[[], bool],
             inject: Callable[[int], Fault | None]) -> Result:
        last = State(proposal.source.revision, proposal.source.keys)
        verified = 0
        expected = None
        fault = None
        pending = False
        try:
            for step in range(proposal.count + 1):
                if cancelled():
                    return Result(Status.CANCELLED, verified, last)
                if not self.identifiable or self.observe() != last:
                    return Result(Status.CONFLICT, verified, last)
                if step == proposal.count:
                    return Result(Status.COMPLETE, verified, last)
                move = proposal.moves[step]
                expected = move.apply(last.order)
                injected = inject(step)
                require(injected is None or type(injected) is Fault, "unknown fault")
                fault = injected
                if not self.identifiable or self.observe() != last:
                    return Result(Status.CONFLICT, verified, last)
                pending = True
                receipt = self._write(move, fault)
                observed = self.observe()
                if (not self.identifiable or observed.order != expected
                        or self._serial != self._verified_serial + 1):
                    return Result(Status.CONFLICT, verified, last, expected, fault)
                if receipt != observed.revision or receipt == last.revision:
                    return Result(Status.UNCERTAIN, verified, last, expected, fault)
                last = observed
                self._verified_serial = self._serial
                verified += 1
                pending = False
                expected = fault = None
        except _Rejected:
            return Result(Status.BLOCKED, verified, last, expected, fault)
        except (_Unconfirmed, KeyboardInterrupt):
            return Result(Status.UNCERTAIN, verified, last, expected, fault)
        except Exception as error:
            status = Status.UNCERTAIN if pending else Status.FAILED
            self._stopped = Result(status, verified, last, expected, fault, type(error).__name__)
            raise
        raise AssertionError("unreachable")

    def reconcile(self) -> tuple[Finding, Snapshot | None]:
        observed = self.observe()
        stop = self._stopped
        require(stop is not None and not self._busy, "no stopped operation")
        if not self.identifiable:
            return Finding.UNKNOWN, None
        if observed == stop.last:
            finding = Finding.NOT_APPLIED
        elif (observed.order == stop.expected and observed.revision != stop.last.revision
              and self._serial == self._verified_serial + 1
              and self._last_was_ours):
            finding = Finding.APPLIED
        else:
            finding = Finding.DIVERGENT
        # Re-key only the observed population for a new review. No positional writes.
        items = tuple(self._source.slots[k.index].item for k in observed.order)
        self._source = Snapshot.from_items(observed.revision, items)
        self._state = State(observed.revision, self._source.keys)
        self._verified_serial = self._serial
        self._stopped = None
        return finding, self._source
