"""Reviewed organizational cuts. No distances, depth inference or downward search."""
from dataclasses import dataclass
from types import MappingProxyType

from backend.domain import label, require
from .taxonomy import Genre, Taxonomy, sequence


CUTS = ("broad", "intermediate", "fine")


@dataclass(frozen=True, slots=True)
class Projection:
    version: str
    taxonomy: str
    broad: tuple[Genre, ...]
    intermediate: tuple[Genre, ...]
    fine: tuple[Genre, ...]
    review: str

    def __post_init__(self):
        for value in (self.version, self.taxonomy, self.review):
            label(value)
        seen = set()
        for cut in CUTS:
            nodes = getattr(self, cut)
            sequence(nodes, Genre)
            require(len(set(nodes)) == len(nodes) and not seen.intersection(nodes),
                    "duplicate or conflicting anchors")
            seen.update(nodes)

    def bind(self, graph: Taxonomy):
        require(graph.version == self.taxonomy, "stale taxonomy projection")
        ranks = {g: rank for rank, cut in enumerate(CUTS) for g in getattr(self, cut)}
        require(ranks.keys() <= graph.parents.keys(), "unknown anchor")
        highest = {}
        index = {}
        shadowed = {}
        for node in graph.order:
            parents = graph.parents[node]
            inherited = max((highest[p] for p in parents), default=-1)
            require(ranks.get(node, inherited) >= inherited, "inverted anchor specificity")
            highest[node] = ranks.get(node, inherited)
            for rank, cut in enumerate(CUTS):
                paths = [index[p, cut] for p in parents]
                anchors = {g for values, _ in paths for g in values}
                if ranks.get(node) == rank:
                    shadowed[node] = anchors.union(*(shadowed[g] for g in anchors))
                    index[node, cut] = ((node,), False)
                else:
                    # A shortcut can expose a redundant anchor above a nearer one.
                    anchors = anchors.difference(*(shadowed[g] for g in anchors))
                    index[node, cut] = (tuple(sorted(anchors)),
                                        not paths or any(gap for _, gap in paths))
        return MappingProxyType(index)


# Explicit cuts for the unchanged authored vocabulary. Nested fine anchors are intentional.
AUTHORED = Projection("authored-1", "synthetic-1", tuple(map(Genre, "abe")), (),
                      tuple(map(Genre, "cdf")), "six-concept comparison panel")


def project(index, selected, cut):
    return tuple(sorted({g for node in selected for g in index[node, cut][0]}))
