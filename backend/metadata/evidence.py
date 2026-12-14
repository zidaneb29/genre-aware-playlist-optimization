"""One event can have multiple retrieval paths. No aggregation into genres."""
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from backend.domain import label, require
from .model import Identity, Kind, check_id


@dataclass(frozen=True, slots=True)
class Origin:
    source: str
    channel: str
    version: str
    license: str
    restriction: str
    split: str | None = None
    line: int | None = None
    column: int | None = None
    observed: datetime | None = None
    annotated: datetime | None = None
    event: str | None = None
    lineage: str | None = None
    verified_lineage: bool = False

    def __post_init__(self):
        require(type(self.verified_lineage) is bool and (not self.verified_lineage or self.lineage),
                "verified lineage needs an identifier")
        for value in (self.source, self.channel, self.version, self.license, self.restriction):
            label(value)
        for value in (self.split, self.event, self.lineage):
            if value is not None:
                label(value)
        for number in (self.line, self.column):
            require(number is None or type(number) is int and number > 0, "invalid position")
        for stamp in (self.observed, self.annotated):
            require(stamp is None or type(stamp) is datetime and stamp.utcoffset() is not None,
                    "expected offset-aware observation")


@dataclass(frozen=True, slots=True)
class Annotation:
    subject: Identity
    level: Kind
    raw: str
    origin: Origin
    group: Identity | None = None

    def __post_init__(self):
        require(type(self.subject) is Identity and type(self.level) is Kind
                and type(self.origin) is Origin, "invalid evidence")
        check_id(self.group, Kind.GROUP)
        label(self.raw)
        for part in self.path:
            label(part)

    @property
    def direct(self):
        return self.subject.kind is self.level

    @property
    def path(self):
        return tuple(self.raw.split("---"))


class Relation(StrEnum):
    DUPLICATE = "exact duplicate"
    EVENT = "same source event"
    SHARED = "known shared lineage"
    POSSIBLE = "possible dependence"
    UNKNOWN = "unknown lineage"
    INDEPENDENT = "independently reviewed pair"


def relation(a: Annotation, b: Annotation, *, independence_reference: str | None = None) -> Relation:
    """Only an explicit pairwise review can establish independence."""
    x, y = a.origin, b.origin
    if a == b:
        return Relation.DUPLICATE
    if x.event and x.event == y.event and x.source == y.source:
        return Relation.EVENT
    if x.lineage and x.lineage == y.lineage:
        return Relation.SHARED if x.verified_lineage and y.verified_lineage else Relation.POSSIBLE
    if not x.lineage or not y.lineage:
        return Relation.UNKNOWN
    if independence_reference is not None and x.verified_lineage and y.verified_lineage:
        label(independence_reference)
        return Relation.INDEPENDENT
    return Relation.POSSIBLE


def possibly_dependent(a: Annotation, b: Annotation, *, independence_reference: str | None = None) -> bool:
    return relation(a, b, independence_reference=independence_reference) is not Relation.INDEPENDENT


def bundles(rows: tuple[Annotation, ...]) -> tuple[tuple[Annotation, ...], ...]:
    """Display partitions only. Compare across partitions with relation before any reuse."""
    groups = {}
    for row in dict.fromkeys(rows):
        key = row.subject, row.level, row.group, row.origin.lineage
        groups.setdefault(key, []).append(row)
    return tuple(tuple(group) for group in groups.values())
