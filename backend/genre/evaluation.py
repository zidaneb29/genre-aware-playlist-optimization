"""Offline evaluation. No references are loaded or generated here."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from enum import StrEnum
from itertools import combinations

from backend.domain import label, require
from backend.metadata.catalog import strict
from backend.metadata.model import Identity, Kind
from .classify import Result, Status, Support
from backend.metadata.evidence import Relation
from .evidence import Level
from .projection import AUTHORED, CUTS, Projection, project
from .mapping import Outcome
from .taxonomy import Genre, Taxonomy, sequence


class Split(StrEnum):
    TUNE = "tune"
    HOLD = "hold"
    SYNTHETIC = "synthetic"


@dataclass(frozen=True, slots=True)
class Reference:
    key: str
    split: Split
    subject: Identity | None
    connections: tuple[str, ...]  # reviewed alias, collaborator, group and performance IDs
    broad: tuple[Genre, ...] = ()
    fine: tuple[Genre, ...] = ()
    reviewers: tuple[str, ...] = ()
    citations: tuple[str, ...] = ()
    families: tuple[str, ...] = ()
    identity_review: str = ""
    adjudication: str = ""
    uncertainty: str = ""
    disagreement: str = ""
    taxonomy: str | None = None
    projection: str = AUTHORED.version
    intermediate: tuple[Genre, ...] = ()

    def __post_init__(self):
        label(self.key)
        label(self.projection)
        require(type(self.split) is Split and (self.subject is None or
                type(self.subject) is Identity and self.subject.kind in (Kind.ARTIST, Kind.RECORDING)),
                "invalid reference")
        for values in (self.connections, self.reviewers, self.citations, self.families):
            sequence(values, str)
            for value in values:
                label(value)
        for values in (self.broad, self.intermediate, self.fine):
            sequence(values, Genre)
            require(len(values) == len(set(values)), "duplicate reference")
        for value in (self.identity_review, self.adjudication, self.uncertainty, self.disagreement):
            if value != "":
                label(value)
        if self.identity_review:
            require(self.subject and self.connections, "missing identity or split connections")
        if self.adjudication:
            label(self.taxonomy)
            require(self.subject and self.identity_review and self.connections
                    and self.citations and self.families and (self.broad or self.intermediate or self.fine)
                    and (self.split is Split.SYNTHETIC or len(set(map(strict, self.reviewers))) >= 2),
                    "missing adjudication records")


@dataclass(frozen=True, slots=True)
class Rate:
    numerator: int
    denominator: int

    @property
    def value(self):
        return self.numerator / self.denominator if self.denominator else None


def audit(references: tuple[Reference, ...]):
    sequence(references, Reference)
    require(len({r.key for r in references}) == len(references), "duplicate target")
    owners = defaultdict(set)
    for ref in references:
        for token in ref.connections:
            owners[token].add(ref.split)
        if ref.subject:
            owners[ref.subject].add(ref.split)
    return tuple(sorted(str(token) for token, splits in owners.items() if len(splits) > 1))


def mapping_rates(results):
    keys = {}
    for result in results:
        for entry in result.explanation.observations:
            if entry.mapping:
                item = entry.evidence
                origin = item.row.origin
                key = origin.source, origin.version, item.row.raw, item.language, item.context
                require(keys.setdefault(key, entry.mapping) == entry.mapping, "inconsistent mapping")
    counts = Counter(m.outcome for m in keys.values())
    return {state: Rate(counts[state], len(keys)) for state in Outcome}


def labels(result, depth):
    return set(getattr(result, depth))


def accuracy(pairs, graph, depth):
    judged = [(labels(ref, depth), result) for ref, result in pairs if labels(ref, depth)]
    answered = hits = tp = predicted = positives = overlap = union = 0
    per_label = defaultdict(Counter)

    def closure(values):
        return {g for node in values for g in (node, *graph.ancestors(node))}

    for truth, result in judged:
        guess = labels(result, depth)
        # A multi-root projection has no unique top choice.
        answered += len(guess) == 1
        hits += len(guess) == 1 and bool(guess & truth)
        tp += len(guess & truth)
        predicted += len(guess)
        positives += len(truth)
        for g in guess | truth:
            per_label[g].update(tp=int(g in guess & truth), pred=int(g in guess),
                                actual=int(g in truth))
        a, b = closure(guess), closure(truth)
        overlap += len(a & b)
        union += len(a | b)
    macro = [2 * per_label[g]["tp"] / (per_label[g]["pred"] + per_label[g]["actual"])
             for g in sorted(per_label) if per_label[g]["actual"]]
    return dict(top=Rate(hits, len(judged)), answered=Rate(hits, answered),
                precision=Rate(tp, predicted), recall=Rate(tp, positives),
                f1=Rate(2 * tp, predicted + positives),
                macro_f1=sum(macro) / len(macro) if macro else None,
                hierarchical_jaccard=Rate(overlap, union))


def disagreement(results, graph):
    disjoint = partial = compared = 0
    exclusions = Counter()
    for result in results:
        ledger = result.explanation.ledger
        groups = defaultdict(set)
        index = result.policy.projection.bind(graph)
        ids = {event: i for i, event in enumerate(ledger.events)}
        for entry in result.explanation.observations:
            if entry.mapping and entry.mapping.outcome is Outcome.MAPPED:
                row = entry.evidence.row
                for cut in CUTS:
                    for g in project(index, entry.mapping.candidates, cut):
                        key = row.subject, row.level, cut, row.origin.source
                        groups[key].add((g, ids[row]))
        for (a, left), (b, right) in combinations(groups.items(), 2):
            if a[:3] != b[:3]:
                continue
            relations = {ledger.relationship(i, j) for _, i in left for _, j in right}
            if relations != {Relation.INDEPENDENT}:
                reason = next(r for r in (Relation.SHARED, Relation.POSSIBLE, Relation.UNKNOWN)
                              if r in relations)
                exclusions[reason] += 1
                continue
            x, y = {g for g, _ in left}, {g for g, _ in right}
            compared += 1
            disjoint += not (x & y)
            partial += bool(x & y) and x != y
    return dict(disjoint=Rate(disjoint, compared), partial=Rate(partial, compared),
                shared=exclusions[Relation.SHARED], possible=exclusions[Relation.POSSIBLE],
                unknown=exclusions[Relation.UNKNOWN],
                dependent_exclusions=exclusions[Relation.SHARED] + exclusions[Relation.POSSIBLE])


def label_gains(before, after):
    """Compare nested, fixed-policy evidence panels. Count labels within a tier."""
    def inputs(result):
        return {x.evidence for x in result.explanation.observations if x.evidence}

    def corroborated(result):
        return {g for g, group in result.explanation.support if len(group) >= 2}

    if (before.policy.support is Support.LEGACY or before.subject != after.subject
            or before.policy != after.policy or before.vocabulary != after.vocabulary
            or before.level is not None and before.level != after.level
            or not inputs(before) <= inputs(after)
            or not set(before.explanation.reviews) <= set(after.explanation.reviews)
            or not set(before.explanation.ledger.scopes) <= set(after.explanation.ledger.scopes)):
        return None
    old = dict(before.explanation.support)
    new = dict(after.explanation.support)
    gained = corroborated(after) - corroborated(before)
    return bool(gained), bool(gained.intersection(old)), bool(new.keys() - old.keys())


def compare(references: tuple[Reference, ...], split: Split,
            systems: dict[str, dict[str, Result]], graph: Taxonomy, *,
            tested_families: tuple[str, ...], frozen_protocol: str | None = None,
            projection: Projection = AUTHORED):
    """First system is baseline. Supply common successful, permitted attempts only."""
    require(type(split) is Split and systems and not audit(references), "split leakage or no systems")
    if split is Split.HOLD:
        label(frozen_protocol)
    sequence(tested_families, str)
    require(tested_families, "declare all source families and imports")
    for source in tested_families:
        label(source)
    refs = {r.key: r for r in references if r.split is split}
    require(refs, "empty split")
    index = projection.bind(graph)
    sources = set(map(strict, tested_families))
    for ref in refs.values():
        require(not ref.adjudication or ref.taxonomy == graph.version, "stale reference")
        require(ref.projection == projection.version and all(
            set(getattr(ref, cut)) <= set(getattr(projection, cut)) for cut in CUTS),
            "wrong reference projection or depth")
    for results in systems.values():
        require(results.keys() == refs.keys(), "unpaired targets")
        settings = set()
        for key, result in results.items():
            require(type(result) is Result and result.taxonomy == graph.version
                    and result.policy.projection == projection
                    and (refs[key].subject is None or refs[key].subject == result.subject),
                    "wrong subject or taxonomy")
            require(result.level is not Level.MANUAL, "separate manual corrections from baselines")
            settings.add((result.policy, result.vocabulary))
            for entry in result.explanation.observations:
                if entry.evidence is None:
                    continue
                sources.add(strict(entry.evidence.row.origin.source))
                if entry.evidence.row.origin.lineage:
                    sources.add(strict(entry.evidence.row.origin.lineage))
                if entry.evidence.family:
                    sources.add(strict(entry.evidence.family))
        require(len(settings) == 1, "inconsistent system versions")
    verified = {k for k, ref in refs.items() if ref.subject and ref.identity_review}
    eligible = {k for k in verified if all(system[k].status not in (Status.RIGHTS, Status.IDENTITY)
                                          for system in systems.values())}
    judged = {k for k in eligible if refs[k].adjudication
              and sources.isdisjoint(map(strict, refs[k].families))}
    baseline = next(iter(systems.values()))
    missing = {k for k in eligible if not baseline[k].selected}
    report = {}
    for name, results in systems.items():
        pairs = [(refs[k], results[k]) for k in sorted(judged)]
        population = [results[k] for k in sorted(eligible)]
        n = len(population)
        answered = sum(bool(r.selected) for r in population)
        gains = sum(bool(results[k].selected) for k in missing)
        stable = sum((results[k].status, results[k].selected) ==
                     (baseline[k].status, baseline[k].selected) for k in eligible)
        levels = Counter(r.level if r.selected else None for r in population)
        changes = [v for k in eligible if (v := label_gains(baseline[k], results[k])) is not None]
        panel = [g for r in population for g in r.selected]
        report[name] = dict(
            projection=projection.version,
            missing_judgments={cut: n - sum(bool(getattr(ref, cut)) for ref, _ in pairs)
                               for cut in CUTS},
            projection_coverage={cut: Rate(sum(bool(index[g, cut][0]) for g in panel), len(panel))
                                 for cut in CUTS},
            incomplete_broad=sum(index[g, "broad"][1] for g in panel),
            intermediate=accuracy(pairs, graph, "intermediate"),
            planned=len(refs), unverified=len(refs) - len(verified), unjudged=n - len(judged),
            excluded_from_pairing=len(verified) - n,
            restricted=sum(r.status is Status.RIGHTS for r in results.values()),
            identity_abstentions=sum(r.status is Status.IDENTITY for r in results.values()),
            coverage=Rate(answered, n), abstention=Rate(n - answered, n),
            fallback=Rate(sum(r.fallback and bool(r.selected) for r in population), n),
            levels={level: Rate(count, n) for level, count in levels.items()},
            mapping=mapping_rates(population), disagreement=disagreement(population, graph),
            broad=accuracy(pairs, graph, "broad"), fine=accuracy(pairs, graph, "fine"),
            stability=Rate(stable, n), marginal=Rate(gains, n),
            recovered=Rate(gains, len(missing)),
            independent_gain=Rate(sum(v[0] for v in changes), len(changes)),
            existing_label_gain=Rate(sum(v[1] for v in changes), len(changes)),
            additional_labels=Rate(sum(v[2] for v in changes), len(changes)))
    return report
