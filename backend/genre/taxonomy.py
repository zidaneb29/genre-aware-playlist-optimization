"""Child-to-parent hierarchy with separate descriptive relations."""
from collections import Counter
from dataclasses import dataclass, field
from enum import StrEnum
from graphlib import TopologicalSorter, CycleError
from types import MappingProxyType
from typing import Mapping

from backend.domain import label, require
from backend.metadata.catalog import strict


def sequence(values, cls):
    require(type(values) is tuple and all(type(x) is cls for x in values),
            "expected immutable typed collection")


@dataclass(frozen=True, order=True, slots=True)
class Genre:
    key: str

    def __post_init__(self):
        label(self.key)
        require(self.key == self.key.strip() and strict(self.key) not in
                {"mixed", "unknown", "ambiguous", "review required", "review-required"},
                "invalid genre key")


@dataclass(frozen=True, slots=True)
class Term:
    text: str
    language: str | None = None

    def __post_init__(self):
        label(self.text)
        if self.language is not None:
            label(self.language)


@dataclass(frozen=True, slots=True)
class Credit:
    source: str
    revision: str
    license: str
    review: str

    def __post_init__(self):
        for value in (self.source, self.revision, self.license, self.review):
            label(value)


@dataclass(frozen=True, slots=True)
class Concept:
    genre: Genre
    name: Term
    credit: Credit

    def __post_init__(self):
        require(type(self.genre) is Genre and type(self.name) is Term
                and type(self.credit) is Credit, "invalid concept")
        Genre(strict(self.name.text))


class EdgeType(StrEnum):
    PARENT = "subgenre_of"
    FUSION = "fusion_of"
    INFLUENCE = "influenced_by"


@dataclass(frozen=True, slots=True)
class Edge:
    child: Genre
    target: Genre
    kind: EdgeType
    credit: Credit

    def __post_init__(self):
        require(type(self.child) is Genre and type(self.target) is Genre
                and self.child != self.target and type(self.kind) is EdgeType
                and type(self.credit) is Credit, "invalid relation")


@dataclass(frozen=True, slots=True)
class Taxonomy:
    version: str
    concepts: tuple[Concept, ...]
    edges: tuple[Edge, ...]
    parents: Mapping[Genre, tuple[Genre, ...]] = field(init=False, compare=False)
    children: Mapping[Genre, tuple[Genre, ...]] = field(init=False, compare=False)
    order: tuple[Genre, ...] = field(init=False)

    def __post_init__(self):
        label(self.version)
        sequence(self.concepts, Concept)
        sequence(self.edges, Edge)
        nodes = sorted({c.genre for c in self.concepts})
        require(nodes and len(nodes) == len(self.concepts), "empty or duplicate nodes")
        parents = {g: [] for g in nodes}
        children = {g: [] for g in nodes}
        seen, fusions = set(), Counter()
        for edge in self.edges:
            a, b = edge.child, edge.target
            key = a, b, edge.kind
            require(a in parents and b in parents and key not in seen,
                    "unknown or duplicate edge")
            seen.add(key)
            if edge.kind is EdgeType.PARENT:
                parents[a].append(b)
                children[b].append(a)
            elif edge.kind is EdgeType.FUSION:
                fusions[a] += 1
        require(all(n >= 2 for n in fusions.values()), "fusion requires multiple inputs")
        for name, graph in (("parents", parents), ("children", children)):
            index = MappingProxyType({g: tuple(sorted(v)) for g, v in graph.items()})
            object.__setattr__(self, name, index)
        try:
            order = tuple(TopologicalSorter(self.parents).static_order())
        except CycleError as exc:
            raise ValueError("cyclic hierarchy") from exc
        object.__setattr__(self, "order", order)

    def _walk(self, start, *graphs):
        require(type(start) is Genre and start in self.parents, "unknown concept")
        seen, todo = {start}, [start]
        while todo:
            node = todo.pop()
            for graph in graphs:
                for other in graph[node]:
                    if other not in seen:
                        seen.add(other)
                        todo.append(other)
        return tuple(sorted(seen - {start}))

    def ancestors(self, g: Genre) -> tuple[Genre, ...]:
        return self._walk(g, self.parents)

    def descendants(self, g: Genre) -> tuple[Genre, ...]:
        return self._walk(g, self.children)

    def components(self) -> tuple[tuple[Genre, ...], ...]:
        seen, groups = set(), []
        for node in self.parents:
            if node not in seen:
                group = (node, *self._walk(node, self.parents, self.children))
                seen.update(group)
                groups.append(group)
        return tuple(groups)
