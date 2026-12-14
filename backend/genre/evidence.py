"""Review assertions supplied by the caller, never inferred from matching names."""
from dataclasses import dataclass
from enum import StrEnum
from itertools import combinations

from backend.domain import label, require
from backend.metadata.catalog import strict
from backend.metadata.evidence import Annotation, Relation, relation
from backend.metadata.model import Identity, Kind
from .taxonomy import sequence


class Level(StrEnum):
    DIRECT = "recording"
    HISTORY = "historical recording"
    RELEASE = "applicable release"
    ARTIST = "artist proxy"
    CAREER = "whole career"
    STYLE = "independent description"
    PERIOD = "release across periods"
    SAMPLE = "representative recording"
    PARTIAL = "partial career"
    CONTEXT = "context only"
    MANUAL = "manual"


RECORDING = (Level.DIRECT, Level.HISTORY, Level.RELEASE, Level.ARTIST)
CAREER = (Level.CAREER, Level.STYLE, Level.PERIOD, Level.SAMPLE, Level.PARTIAL)
RELEASES = (Kind.GROUP, Kind.RELEASE)


@dataclass(frozen=True, slots=True)
class Attribution:
    target: Identity
    row: Annotation
    level: Level
    review: str
    permitted: bool = False
    language: str | None = None
    context: str | None = None
    period: str | None = None
    family: str | None = None
    applicable: bool = False
    derived_from: tuple[Annotation, ...] = ()
    veto: str | None = None

    def __post_init__(self):
        require(type(self.target) is Identity and type(self.row) is Annotation
                and type(self.level) is Level and type(self.permitted) is bool
                and type(self.applicable) is bool,
                "invalid attribution")
        label(self.review)
        sequence(self.derived_from, Annotation)
        for value in (self.language, self.context, self.period, self.family, self.veto):
            if value is not None:
                label(value)
        target, row, level = self.target, self.row, self.level
        require(target.kind in (Kind.ARTIST, Kind.RECORDING), "invalid subject")
        if level is Level.CONTEXT:
            return
        if row.subject != target:
            require(self.applicable, "reviewed cross-entity applicability required")
        require(row.direct and level in (RECORDING if target.kind is Kind.RECORDING else CAREER),
                "wrong strategy or indirect assertion")
        if level in (Level.DIRECT, Level.HISTORY, Level.CAREER, Level.STYLE):
            require(row.subject == target, "wrong evidence subject")
        if level is Level.DIRECT:
            require(row.origin.channel != "AcousticBrainz SQLite", "historical evidence")
        if level is Level.ARTIST:
            require(row.level is Kind.ARTIST, "artist evidence required")
        if level in (Level.RELEASE, Level.PERIOD):
            require(row.level in RELEASES, "release evidence required")
        if level is Level.PERIOD:
            require(self.period and self.group, "missing period or release group")
        if level is Level.SAMPLE:
            require(row.level is Kind.RECORDING and self.group, "missing sample group")
        if level is Level.PARTIAL:
            require(row.subject == target or row.level in (*RELEASES, Kind.RECORDING),
                    "unsupported proxy")
        if row.level is Kind.GROUP:
            require(row.group in (None, row.subject), "contradictory group")

    @property
    def group(self):
        return self.row.subject if self.row.level is Kind.GROUP else self.row.group


@dataclass(frozen=True, slots=True)
class PairReview:
    left: Annotation
    right: Annotation
    reviewer: str
    citation_left: str
    citation_right: str
    rationale: str
    revision: str = "review-1"

    def __post_init__(self):
        for value in (self.reviewer, self.citation_left, self.citation_right, self.rationale,
                      self.revision):
            label(value)
        require(type(self.left) is Annotation and type(self.right) is Annotation
                and self.citation_left.strip() != self.citation_right.strip()
                and relation(self.left, self.right, independence_reference=self.rationale)
                is Relation.INDEPENDENT, "unreviewable pair")

    @property
    def key(self):
        return frozenset((self.left, self.right))


@dataclass(frozen=True, slots=True)
class Trace:
    unit: int
    reasons: tuple[str, ...]


def legacy_lineage(rows: tuple[Attribution, ...], reviews: tuple[PairReview, ...],
            career: bool) -> tuple[Trace, ...]:
    """Union every unproven pair, including indirect dependencies and edition caps."""
    sequence(reviews, PairReview)
    proofs = {r.key: r for r in reviews}
    unique = {}
    for i, item in enumerate(rows):
        if item.permitted and item.level is not Level.CONTEXT:
            unique.setdefault(item.row, i)
    require(len(proofs) == len(reviews) and all(k <= unique.keys() for k in proofs),
            "duplicate or unrelated pair review")
    parent = list(range(len(rows)))
    reasons = [set() for _ in rows]

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def join(i, j, reason):
        a, b = sorted((root(i), root(j)))
        parent[b] = a
        reasons[j].add(reason)

    seen = {}
    for i, item in enumerate(rows):
        if not item.permitted or item.level is Level.CONTEXT:
            reasons[i].add("outside lineage analysis")
            continue
        row, origin = item.row, item.row.origin
        tokens = []
        if unique[row] != i:
            join(unique[row], i, Relation.DUPLICATE.value)
        if origin.event:
            tokens.append((Relation.EVENT.value, origin.source, origin.event))
        if origin.lineage:
            tokens.append(("lineage", origin.lineage))
        if item.family:
            tokens.append(("possible shared family", strict(item.family)))
        if career and row.level in (*RELEASES, Kind.RECORDING):
            tokens.append(("same subject or edition", row.subject))
            if item.group:
                tokens.append(("same release group", item.group))
        for token in tokens:
            j = seen.setdefault(token, i)
            if j != i:
                reason = token[0]
                if reason == "lineage":
                    reason = relation(rows[j].row, row).value
                join(j, i, reason)

    # Without reviews the complete dependency graph is connected. A star suffices.
    indices = list(unique.values())
    pairs = (combinations(indices, 2) if proofs else
             ((indices[0], j) for j in indices[1:]))
    for i, j in pairs:
        a, b = rows[i].row, rows[j].row
        if frozenset((a, b)) not in proofs:
            join(i, j, relation(a, b).value)
    return tuple(Trace(root(i), tuple(sorted(reasons[i]))) for i in range(len(rows)))
