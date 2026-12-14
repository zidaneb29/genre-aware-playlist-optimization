"""Blocking keys broaden search only. Never discard display metadata."""
from collections import defaultdict
from dataclasses import dataclass
from enum import StrEnum
from heapq import nsmallest
import re
from typing import Iterable, Protocol
import unicodedata as ud

from backend.domain import require
from .model import Candidate, Observation


def strict(text: str) -> str:
    return " ".join(ud.normalize("NFC", text.casefold()).split())


def loose(text: str) -> str:
    folded = ud.normalize("NFKD", strict(text))
    return "".join(c for c in folded if c.isalnum())


def base(text: str) -> str:
    return loose(re.split(r"\s*[\[(]|\s+[-–—]\s+|\s+(?:feat\.?|ft\.)\s+",
                          strict(text), maxsplit=1)[0])


class Scope(StrEnum):
    EXACT = "recording and related tracks"
    DISCOVERY = "discovery"


class State(StrEnum):
    OK = "complete"
    TRUNCATED = "truncated"
    UNAVAILABLE = "retrieval unavailable"
    RESTRICTED = "rights restricted"


@dataclass(frozen=True, slots=True)
class Batch:
    state: State
    rows: tuple[Candidate, ...] = ()
    scope: Scope = Scope.DISCOVERY

    def __post_init__(self):
        require(type(self.scope) is Scope and type(self.state) is State and type(self.rows) is tuple
                and all(type(c) is Candidate for c in self.rows)
                and (not self.rows or self.state in (State.OK, State.TRUNCATED)),
                "invalid retrieval")


class Catalog(Protocol):
    def find(self, query: Observation) -> Batch: ...


def keys(row: Observation):
    if row.context.track:
        yield "track", row.context.track
    for name in ("recording", "isrc"):
        if value := getattr(row, name):
            yield name, value
    if row.title and base(row.title):
        yield "title", base(row.title)
    if row.primary:
        yield "artist", row.primary
    if row.credits:
        artist = row.credits[0]
        for spelling in (artist.name, *artist.aliases):
            if value := loose(spelling):
                yield "name", value


class Offline:
    def __init__(self, rows: Iterable[Candidate], limit: int = 64):
        require(type(limit) is int and limit > 0, "invalid limit")
        self.limit = limit
        self.index = defaultdict(set)
        for candidate in rows:
            require(type(candidate) is Candidate, "invalid candidate")
            for key in keys(candidate.data):
                self.index[key].add(candidate)

    def find(self, query: Observation) -> Batch:
        exact = self.index.get(("recording", query.recording))
        scope = Scope.EXACT if exact else Scope.DISCOVERY
        pool = set(exact or ())
        if not exact:
            for key in keys(query):
                pool.update(self.index.get(key, ()))
        # Close over recording and release-track assertions, never whole releases.
        pending = list(pool)
        if query.context.track:
            pending.extend(self.index.get(("track", query.context.track), ()))
        seen = set()
        while pending:
            candidate = pending.pop()
            pool.add(candidate)
            row = candidate.data
            for key in (("recording", row.recording), ("track", row.context.track)):
                if key[1] and key not in seen:
                    seen.add(key)
                    pending.extend(self.index.get(key, ()))

        def priority(c: Candidate):
            row = c.data
            return (not (query.recording and query.recording == row.recording),
                    not (query.isrc and query.isrc == row.isrc),
                    not (query.title and row.title and base(query.title)
                         and base(query.title) == base(row.title)),
                    not (query.primary and row.primary == query.primary),
                    row.version != query.version, row.recording, repr(c))

        ordered = nsmallest(self.limit, pool, key=priority)
        state = State.TRUNCATED if len(pool) > self.limit else State.OK
        return Batch(state, tuple(ordered), scope)
