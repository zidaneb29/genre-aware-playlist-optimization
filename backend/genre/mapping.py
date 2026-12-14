"""Explicit reviewed vocabulary. Even a canonical spelling needs a source rule."""
from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType
from typing import Mapping

from backend.domain import label, require
from backend.metadata.catalog import strict
from .taxonomy import Credit, Genre, Taxonomy, Term, sequence


class Outcome(StrEnum):
    MAPPED = "mapped"
    UNKNOWN = "unknown"
    AMBIGUOUS = "ambiguous"
    INVALID = "invalid"
    EXCLUDED = "descriptor"


@dataclass(frozen=True, slots=True)
class Alias:
    provider: str
    dataset: str
    term: Term
    taxonomy: str
    candidates: tuple[Genre, ...]
    credit: Credit
    descriptor: str | None = None
    context: str | None = None
    override: bool = False

    def __post_init__(self):
        for value in (self.provider, self.dataset, self.taxonomy):
            label(value)
        require(type(self.term) is Term and type(self.credit) is Credit
                and type(self.override) is bool, "invalid rule")
        sequence(self.candidates, Genre)
        require(len(set(self.candidates)) == len(self.candidates)
                and bool(self.candidates) == (self.descriptor is None), "invalid targets")
        for value in (self.context, self.descriptor):
            if value is not None:
                label(value)
        path(self.term.text)


def path(raw: str) -> tuple[str, ...]:
    label(raw)
    parts = raw.split("---")
    for part in parts:
        label(part)
        require(all(c.isprintable() or c.isspace() for c in part), "invalid character")
    return tuple(map(strict, parts))


@dataclass(frozen=True, slots=True)
class MappingResult:
    outcome: Outcome
    rule: Alias | None = None

    @property
    def candidates(self):
        return self.rule.candidates if self.rule else ()


@dataclass(frozen=True, slots=True)
class Vocabulary:
    version: str
    graph: Taxonomy
    rules: tuple[Alias, ...]
    _index: Mapping[tuple, Alias] = field(init=False, compare=False, repr=False)

    def __post_init__(self):
        label(self.version)
        require(type(self.graph) is Taxonomy, "expected taxonomy")
        sequence(self.rules, Alias)
        index = {}
        for rule in sorted(self.rules, key=lambda r: r.override):
            require(rule.taxonomy == self.graph.version
                    and all(g in self.graph.parents for g in rule.candidates), "stale mapping")
            key = (rule.provider, rule.dataset, path(rule.term.text),
                   rule.term.language, rule.context)
            previous = index.get(key)
            require((previous is None and not rule.override) or
                    (previous and not previous.override and rule.override),
                    "conflicting or orphan override")
            index[key] = rule
        object.__setattr__(self, "_index", MappingProxyType(index))

    def lookup(self, provider: str, dataset: str, raw: str, language: str | None = None,
               context: str | None = None) -> MappingResult:
        try:
            label(provider)
            label(dataset)
            for value in (language, context):
                if value is not None:
                    label(value)
            key = provider, dataset, path(raw), language, context
        except ValueError:
            return MappingResult(Outcome.INVALID)
        rule = self._index.get(key)
        if not rule:
            return MappingResult(Outcome.UNKNOWN)
        status = (Outcome.EXCLUDED if rule.descriptor else
                  Outcome.AMBIGUOUS if len(rule.candidates) > 1 else Outcome.MAPPED)
        return MappingResult(status, rule)
