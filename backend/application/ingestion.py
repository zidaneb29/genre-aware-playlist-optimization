from copy import deepcopy
from dataclasses import dataclass
from typing import Callable, Protocol

from backend.domain import Credit, Item, Revision, Snapshot, require

PAGE_SIZE = 100
MAX_PAGES = 1000
MAX_DELAY = 10
MAX_ATTEMPTS = 4
BUDGET = 20


class ReadFailure(Exception):
    def __init__(self, reason: str, delay: int | None = None):
        super().__init__(reason)
        self.reason = reason
        self.delay = delay


@dataclass
class VirtualClock:
    seconds: int = 0

    def advance(self, seconds: int) -> None:
        self.seconds += seconds


def retry[T](operation: Callable[[], T], clock: VirtualClock, started: int) -> T:
    for attempt in range(1, MAX_ATTEMPTS + 1):
        if clock.seconds - started > BUDGET:
            raise ReadFailure("budget exhausted")
        try:
            result = operation()
        except ReadFailure as error:
            if error.reason not in ("throttle", "transient"):
                raise
            if attempt == MAX_ATTEMPTS:
                raise ReadFailure("attempts exhausted") from error
            delay = error.delay
            if delay is None and error.reason == "transient":
                delay = 1
            if type(delay) is not int or not 0 <= delay <= MAX_DELAY:
                raise ReadFailure("invalid or excessive delay") from error
            if clock.seconds - started + delay > BUDGET:
                raise ReadFailure("budget exhausted") from error
            clock.advance(delay)
        else:
            if clock.seconds - started > BUDGET:
                raise ReadFailure("budget exhausted")
            return result
    raise AssertionError("unreachable")


def fields(raw: object, required: set[str], *optional: str) -> dict:
    require(type(raw) is dict and required <= raw.keys() <= required.union(optional),
            "missing or unexpected fields")
    return raw


def parse(raw: object) -> Item:
    row = fields(raw, {"local", "item"}, "added")
    local = row["local"]
    added = row.get("added")
    if row["item"] is None:
        return Item("null", "unavailable", local, None, (), added=added)
    data = fields(row["item"], {"kind", "availability", "artists"},
                  "title", "catalog", "recording")
    require(data["kind"] != "null" and type(data["artists"]) is list,
            "invalid item or artist list")
    artists = tuple(Credit(**fields(a, {"name"}, "identity")) for a in data["artists"])
    return Item(data["kind"], data["availability"], local, data.get("title"), artists,
                data.get("catalog"), data.get("recording"), added)


class MalformedSlot(ValueError):
    def __init__(self, index: int):
        self.index = index
        super().__init__(f"malformed occurrence at position {index}")


@dataclass(frozen=True, slots=True)
class Cursor:
    revision: Revision
    offset: int

    def __post_init__(self):
        require(type(self.revision) is Revision and type(self.offset) is int
                and 0 <= self.offset < PAGE_SIZE * MAX_PAGES
                and self.offset % PAGE_SIZE == 0, "invalid cursor")


class Reader(Protocol):
    def revision(self) -> Revision: ...
    def page(self, cursor: Cursor) -> dict: ...


class SyntheticReader:
    def __init__(self, revision: Revision, rows: list):
        require(type(revision) is Revision and type(rows) is list, "invalid source")
        self.current = revision
        self._rows = deepcopy(rows)

    def revision(self) -> Revision:
        return self.current

    def page(self, cursor: Cursor) -> dict:
        total = len(self._rows)
        require(type(cursor) is Cursor and cursor.revision == self.current
                and cursor.offset < max(total, 1), "unknown page")
        end = cursor.offset + PAGE_SIZE
        return dict(offset=cursor.offset, total=total,
                    items=deepcopy(self._rows[cursor.offset:end]),
                    next=Cursor(self.current, end) if end < total else None)


def ingest(reader: Reader, clock: VirtualClock | None = None) -> Snapshot:
    clock = clock or VirtualClock()
    started = clock.seconds
    revision = retry(reader.revision, clock, started)
    cursor = Cursor(revision, 0)
    total = None
    slots: list[Item] = []
    for _ in range(MAX_PAGES):
        raw = retry(lambda: reader.page(cursor), clock, started)
        page = fields(raw, {"offset", "total", "items", "next"})
        count, rows = page["total"], page["items"]
        require(type(count) is int and 0 <= count <= MAX_PAGES * PAGE_SIZE
                and (total is None or total == count), "invalid or changed total")
        total = count
        require(type(page["offset"]) is int and page["offset"] == len(slots)
                and type(rows) is list and len(rows) == min(PAGE_SIZE, total - len(slots)),
                "missing, overlapping or truncated page")
        for row in rows:
            try:
                item = parse(row)
            except (TypeError, ValueError):
                raise MalformedSlot(len(slots)) from None
            slots.append(item)
        if len(slots) == total:
            require(page["next"] is None, "unexpected continuation")
            final = retry(reader.revision, clock, started)
            require(type(final) is Revision and final == revision, "revision drift")
            return Snapshot.from_items(revision, slots)
        cursor = Cursor(revision, len(slots))
        require(type(page["next"]) is Cursor and page["next"] == cursor,
                "invalid continuation")
    raise ValueError("page limit exceeded")
