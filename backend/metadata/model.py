"""Identifiers here are verified assertions from the supplying catalog or caller."""
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
import re

from backend.domain import label, require


class Kind(StrEnum):
    ARTIST = "artist"
    RECORDING = "recording"
    TRACK = "release-track"
    RELEASE = "release"
    GROUP = "release-group"
    WORK = "work"


@dataclass(frozen=True, slots=True, order=True)
class Identity:
    kind: Kind
    namespace: str
    value: str

    def __post_init__(self):
        require(type(self.kind) is Kind, "unknown kind")
        label(self.namespace)
        label(self.value)
        require(bool(re.fullmatch("[a-z][a-z0-9.-]*", self.namespace))
                and self.namespace != "isrc", "invalid identity namespace")
        pattern = {
            "mbid": r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}",
            "qid": r"Q[1-9][0-9]*",
        }.get(self.namespace, r"[^\s\x00-\x1f]+")
        require(bool(re.fullmatch(pattern, self.value)), "invalid identifier")
        if self.namespace == "mbid":
            require(self.value != "00000000-0000-0000-0000-000000000000", "nil identifier")


def check_id(value: Identity | None, kind: Kind):
    if value is not None:
        require(type(value) is Identity and value.kind is kind, "wrong entity")


@dataclass(frozen=True, slots=True)
class Artist:
    name: str
    identity: Identity | None = None
    aliases: tuple[str, ...] = ()

    def __post_init__(self):
        label(self.name)
        check_id(self.identity, Kind.ARTIST)
        require(type(self.aliases) is tuple, "immutable aliases required")
        for alias in self.aliases:
            label(alias)


@dataclass(frozen=True, slots=True)
class Context:
    track: Identity | None = None
    release: Identity | None = None
    group: Identity | None = None
    edition: str | None = None
    released: date | None = None

    def __post_init__(self):
        check_id(self.track, Kind.TRACK)
        check_id(self.release, Kind.RELEASE)
        check_id(self.group, Kind.GROUP)
        if self.edition is not None:
            label(self.edition)
        require(self.released is None or type(self.released) is date, "invalid release date")


@dataclass(frozen=True, slots=True)
class Observation:
    title: str | None
    credits: tuple[Artist, ...] = ()
    recording: Identity | None = None
    duration_ms: int | None = None
    version: str | None = None
    context: Context = Context()
    work: Identity | None = None
    isrc: str | None = None
    reliable: bool = True

    def __post_init__(self):
        for value in (self.title, self.version):
            if value is not None:
                label(value)
        require(type(self.credits) is tuple and all(type(a) is Artist for a in self.credits),
                "credits must be ordered artists")
        check_id(self.recording, Kind.RECORDING)
        check_id(self.work, Kind.WORK)
        require(type(self.context) is Context and type(self.reliable) is bool, "invalid context")
        require(self.duration_ms is None or type(self.duration_ms) is int
                and self.duration_ms > 0, "invalid duration")
        require(self.isrc is None or type(self.isrc) is str and bool(
            re.fullmatch("[A-Z]{2}[A-Z0-9]{3}[0-9]{7}", self.isrc)), "invalid ISRC")

    @property
    def primary(self) -> Identity | None:
        return self.credits[0].identity if self.credits else None


@dataclass(frozen=True, slots=True)
class Candidate:
    data: Observation
    source: str

    def __post_init__(self):
        require(type(self.data) is Observation and self.data.recording is not None,
                "missing recording identity")
        label(self.source)
