"""Immutable values and positional operations. No provider or I/O dependencies."""
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
import json
import re
from typing import Sequence, TypeVar


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def label(value: object) -> None:
    require(type(value) is str and 0 < len(value) <= 512 and bool(value.strip()),
            "expected nonempty text up to 512 characters")


@dataclass(frozen=True, slots=True)
class Revision:
    source: str
    version: str

    def __post_init__(self):
        label(self.source)
        label(self.version)


@dataclass(frozen=True, slots=True)
class Key:
    revision: Revision
    index: int
    digest: str = ""

    def __post_init__(self):
        require(type(self.revision) is Revision and type(self.index) is int
                and self.index >= 0 and type(self.digest) is str, "invalid source position")


@dataclass(frozen=True, slots=True)
class Credit:
    name: str
    identity: str | None = None

    def __post_init__(self):
        label(self.name)
        if self.identity is not None:
            label(self.identity)


@dataclass(frozen=True, slots=True)
class Item:
    kind: str
    availability: str
    local: bool
    title: str | None
    artists: tuple[Credit, ...]
    catalog: str | None = None
    recording: str | None = None
    added: str | None = None

    def __post_init__(self):
        label(self.kind)
        label(self.availability)
        require(self.availability in ("available", "unavailable", "restricted")
                and type(self.local) is bool, "invalid status")
        require(type(self.artists) is tuple and all(type(a) is Credit for a in self.artists),
                "invalid credits")
        for value in (self.catalog, self.recording):
            if value is not None:
                label(value)
        if self.added is not None:
            label(self.added)
            require(bool(re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
                r"(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])",
                self.added)), "invalid addition time")
            datetime.fromisoformat(self.added)
        if self.kind == "null":
            require(self.availability == "unavailable" and not self.local
                    and self.title is None and not any((self.artists, self.catalog, self.recording)),
                    "invalid null slot")
        else:
            if self.local:
                require(self.title is None or (type(self.title) is str and len(self.title) <= 512),
                        "invalid local title")
            else:
                label(self.title)
            require(not self.local or (self.kind == "track" and self.catalog is None),
                    "invalid local track")

    @property
    def non_music(self) -> bool:
        """Recognized synthetic non-music kinds. Unknown types stay protected."""
        return self.kind in ("episode", "audiobook", "chapter")

    @property
    def supported(self) -> bool:
        return self.kind == "track" and (self.local or self.catalog is not None)

    @property
    def movable(self) -> bool:
        return self.supported and self.availability == "available"

    @property
    def music_candidate(self) -> bool:
        """Default metadata prerequisites only. Identity resolution is deferred."""
        return (self.movable and not self.local and bool(self.artists)
                and self.artists[0].identity is not None)


@dataclass(frozen=True, slots=True)
class Occurrence:
    key: Key
    item: Item

    def __post_init__(self):
        require(type(self.key) is Key and type(self.item) is Item, "invalid occurrence")


type Order = tuple[Key, ...]


def _digest(items: Sequence[Item]) -> str:
    result = sha256()
    for item in items:
        require(type(item) is Item, "invalid snapshot item")
        row = [item.kind, item.availability, item.local, item.title,
               [(a.name, a.identity) for a in item.artists],
               item.catalog, item.recording, item.added]
        result.update(json.dumps(row, separators=(",", ":")).encode("ascii"))
        result.update(b"\n")
    return result.hexdigest()


@dataclass(frozen=True, slots=True)
class Snapshot:
    revision: Revision
    slots: tuple[Occurrence, ...]

    @classmethod
    def from_items(cls, revision: Revision, items: Sequence[Item]) -> "Snapshot":
        frozen = tuple(items)
        digest = _digest(frozen)
        return cls(revision, tuple(Occurrence(Key(revision, i, digest), item)
                                   for i, item in enumerate(frozen)))

    def __post_init__(self):
        require(type(self.revision) is Revision and type(self.slots) is tuple,
                "invalid snapshot")
        require(all(type(s) is Occurrence for s in self.slots), "invalid occurrence")
        digest = _digest(tuple(s.item for s in self.slots))
        for i, slot in enumerate(self.slots):
            require(slot.key == Key(self.revision, i, digest),
                    "inconsistent original position or revision")

    @property
    def keys(self) -> Order:
        return tuple(slot.key for slot in self.slots)


def validate(source: Snapshot, proposed: Sequence[Key]) -> Order:
    require(type(proposed) in (list, tuple), "expected a list or tuple of keys")
    target = tuple(proposed)
    require(len(target) == len(source.slots), "missing or extra occurrences")
    seen = set()
    for key in target:
        require(type(key) is Key and key.revision == source.revision,
                "foreign or stale occurrence")
        require(key.index < len(target), "unexpected position")
        require(key == source.slots[key.index].key, "snapshot content mismatch")
        require(key.index not in seen, "duplicate occurrence key")
        seen.add(key.index)
    return target


T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class Move:
    range_start: int
    range_length: int
    insert_before: int

    def __post_init__(self):
        a, size, gap = self.range_start, self.range_length, self.insert_before
        require(all(type(x) is int for x in (a, size, gap))
                and a >= 0 and size > 0 and gap >= 0 and not a < gap < a + size,
                "invalid range or interior gap")

    def apply(self, order: tuple[T, ...]) -> tuple[T, ...]:
        """Both endpoints are no-ops. Gap is measured before removal."""
        a, gap = self.range_start, self.insert_before
        b = a + self.range_length
        require(type(order) is tuple and max(b, gap) <= len(order), "out of bounds")
        if gap <= a:
            return order[:gap] + order[a:b] + order[gap:a] + order[b:]
        return order[:a] + order[b:gap] + order[a:b] + order[gap:]


@dataclass(frozen=True, slots=True)
class Plan:
    source: Snapshot
    target: Order
    moves: tuple[Move, ...]

    @property
    def count(self) -> int:
        return len(self.moves)


def plan(source: Snapshot, proposed: Sequence[Key]) -> Plan:
    target = validate(source, proposed)
    # Every protected slot divides the sequence into independent intervals.
    intervals = []
    interval = 0
    for i, slot in enumerate(source.slots):
        if not slot.item.movable:
            require(target[i] == slot.key, f"preview only: protected position {i} must stay fixed")
            interval += 1
        intervals.append(interval)
    for i, key in enumerate(target):
        require(intervals[i] == intervals[key.index],
                f"cannot cross a protected position to reach index {i}")
    original = source.keys
    # Search integer positions to avoid repeated structured key comparisons.
    current = list(range(len(original)))
    goal = [k.index for k in target]
    moves = []
    i = 0
    while i < len(goal):
        if current[i] == goal[i]:
            i += 1
            continue
        start = current.index(goal[i], i)
        end = start + 1
        while end < len(goal) and current[end] == goal[i + end - start]:
            end += 1
        moves.append(Move(start, end - start, i))
        current[i:end] = current[start:end] + current[i:start]
        i += end - start

    replay = original
    for move in moves:
        replay = move.apply(replay)
    require(replay == target and validate(source, replay) == target
            and original == source.keys, "plan verification failed")
    return Plan(source, target, tuple(moves))
