"""Only positive facts connect events. An absent review creates no edge."""
from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import date
from graphlib import TopologicalSorter
from itertools import product

from backend.domain import label, require
from backend.metadata.catalog import strict
from backend.metadata.evidence import Annotation, Relation
from backend.metadata.model import Kind
from .evidence import Attribution, PairReview, Trace, RELEASES
from .taxonomy import sequence


@dataclass(frozen=True, slots=True)
class Scope:
    family: str
    source: str
    dataset: str
    channel: str
    field: Kind

    def __post_init__(self):
        for value in (self.family, self.source, self.dataset, self.channel):
            label(value)
        require(type(self.field) is Kind, "invalid field scope")

    def matches(self, item):
        origin = item.row.origin
        return (item.family and strict(item.family) == strict(self.family)
                and (origin.source, origin.version, origin.channel, item.row.level)
                == (self.source, self.dataset, self.channel, self.field))


@dataclass(frozen=True, slots=True)
class FamilyReview:
    revision: str
    left: Scope
    right: Scope
    start: date
    end: date
    expires: date
    reviewer: str
    citations: tuple[str, ...]
    rationale: str
    exceptions: tuple[Annotation, ...] = ()

    def __post_init__(self):
        for value in (self.revision, self.reviewer, self.rationale):
            label(value)
        sequence(self.citations, str)
        sequence(self.exceptions, Annotation)
        for citation in self.citations:
            label(citation)
        require(type(self.left) is Scope and type(self.right) is Scope
                and strict(self.left.family) != strict(self.right.family)
                and len(set(x.strip() for x in self.citations)) >= 2
                and all(type(x) is date for x in (self.start, self.end, self.expires))
                and self.start <= self.end <= self.expires, "invalid family review")


@dataclass(frozen=True, slots=True)
class Ledger:
    events: tuple[Annotation, ...]
    roots: tuple[frozenset[int], ...]
    families: tuple[frozenset[str], ...]
    caps: tuple[frozenset, ...]
    independent: frozenset[tuple[int, int]]
    conflicts: tuple[str, ...]
    scopes: tuple[FamilyReview, ...]
    checks: int

    def relationship(self, i, j):
        if i == j:
            return Relation.DUPLICATE
        a, b = self.events[i].origin, self.events[j].origin
        if a.event and (a.source, a.event) == (b.source, b.event):
            return Relation.EVENT
        if self.roots[i] & self.roots[j]:
            return Relation.SHARED
        if self.families[i] & self.families[j]:
            return Relation.POSSIBLE
        if (min(i, j), max(i, j)) in self.independent:
            return Relation.INDEPENDENT
        return Relation.UNKNOWN

    def compatible(self, i, j):
        return (min(i, j), max(i, j)) in self.independent and not self.caps[i] & self.caps[j]


def build(rows: tuple[Attribution, ...], reviews: tuple[PairReview, ...], career: bool,
          revision: str, scopes: tuple[FamilyReview, ...], as_of: date | None):
    sequence(reviews, PairReview)
    sequence(scopes, FamilyReview)
    require(as_of is None or type(as_of) is date, "invalid review date")
    events = tuple(sorted({r.row for r in rows if r.permitted}, key=repr))
    ids = {event: i for i, event in enumerate(events)}
    parent = list(range(len(events)))
    reasons = [set() for _ in rows]
    tokens, seen = {}, set()

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def connect(token, i, pos, reason):
        other = tokens.setdefault(token, i)
        if other != i:
            a, b = sorted((find(i), find(other)))
            parent[b] = a
            reasons[pos].add(reason.value)

    for pos, item in enumerate(rows):
        if not item.permitted:
            reasons[pos].add("restricted")
            continue
        i = ids[item.row]
        if i in seen:
            reasons[pos].add(Relation.DUPLICATE.value)
        seen.add(i)
        origin = item.row.origin
        if origin.event:
            connect(("event", origin.source, origin.event), i, pos, Relation.EVENT)
        if origin.verified_lineage:
            connect(("origin", origin.lineage), i, pos, Relation.SHARED)
        else:
            reasons[pos].add((Relation.POSSIBLE if origin.lineage else Relation.UNKNOWN).value)

    # Derivation propagates all upstream constraints without merging the parents.
    parents, families, caps = defaultdict(set), defaultdict(set), defaultdict(set)
    assigned = defaultdict(set)
    for item in rows:
        if not item.permitted:
            continue
        row = item.row
        node = find(ids[row])
        require(all(p in ids for p in item.derived_from), "missing or unauthorized upstream")
        parents[node].update(find(ids[p]) for p in item.derived_from)
        if item.family:
            assigned[node].add(strict(item.family))
            families[node].add("family/" + strict(item.family))
        if row.origin.lineage:
            families[node].add("lineage/" + row.origin.lineage)
        if career and row.level in (*RELEASES, Kind.RECORDING):
            caps[node].add(row.subject)
            if item.group:
                caps[node].add(item.group)
    ambiguous = {n for n in assigned if len(assigned[n]) > 1}
    conflicts = [f"contradictory family assignments at {n}" for n in sorted(ambiguous)]
    roots = {}
    for node in TopologicalSorter(parents).static_order():
        roots[node] = {node}
        for p in parents[node]:
            roots[node].update(roots[p])
            families[node].update(families[p])
            caps[node].update(caps[p])

    def expand(table):
        frozen = {n: frozenset(table[n]) for n in roots}
        return tuple(frozen[find(i)] for i in range(len(events)))

    origins, possible, limits = map(expand, (roots, families, caps))
    edges, checked = set(), set()

    def certify(i, j, certificate):
        key = min(i, j), max(i, j)
        if key in checked:
            return
        checked.add(key)
        common = origins[i] & origins[j]
        overlap = possible[i] & possible[j]
        if (origins[i] | origins[j]) & ambiguous:
            conflicts.append(f"{certificate} invalid for {key} due to conflicting family scopes")
        elif common or overlap:
            reason = f"shared roots {sorted(common)}" if common else f"family {sorted(overlap)}"
            conflicts.append(f"{certificate} contradicts {key} via {reason}")
        else:
            edges.add(key)

    for index, review in enumerate(reviews):
        require(review.revision == revision and review.left in ids and review.right in ids,
                "stale or unrelated pair review")
        i, j = ids[review.left], ids[review.right]
        require((min(i, j), max(i, j)) not in checked, "duplicate pair review")
        certify(i, j, f"pair {index}")
    for index, scope in enumerate(scopes):
        require(scope.revision == revision and as_of and scope.end <= as_of <= scope.expires,
                "stale family review")
        exceptions = {find(ids[x]) for x in scope.exceptions if x in ids}

        def matches(side):
            return {ids[item.row] for item in rows if item.permitted and side.matches(item)
                    and item.row.origin.verified_lineage and item.row.origin.annotated
                    and scope.start <= item.row.origin.annotated.date() <= scope.end
                    and origins[ids[item.row]].isdisjoint(exceptions)}

        for i, j in product(matches(scope.left), matches(scope.right)):
            certify(i, j, f"scope {index}")
    traces = tuple(Trace(ids[r.row] if r.permitted else -1, tuple(sorted(reasons[i])))
                   for i, r in enumerate(rows))
    # Exception lists can themselves contain raw annotations. Expose only authorized
    # packet entries in diagnostics, leaving the caller's original certificate intact.
    if scopes:
        scopes = tuple(replace(scope, exceptions=tuple(x for x in scope.exceptions if x in ids))
                       for scope in scopes)
    return Ledger(events, origins, possible, limits, frozenset(edges),
                  tuple(sorted(conflicts)), scopes, len(checked)), traces
