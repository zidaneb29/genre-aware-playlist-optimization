"""Ordinal, provisional policies. A unit can support each label at most once."""
from collections import defaultdict
from dataclasses import dataclass, replace
from enum import StrEnum
from datetime import date
from itertools import combinations

from backend.domain import label, require
from backend.metadata.model import Identity, Kind
from .evidence import Attribution, CAREER, RECORDING, Level, PairReview, Trace, legacy_lineage
from .projection import AUTHORED, CUTS, Projection, project
from .provenance import FamilyReview, Ledger, build
from .mapping import MappingResult, Outcome, Vocabulary
from .taxonomy import Genre, Taxonomy, sequence


class Method(StrEnum):
    PRIORITY = "level only"
    UNITS = "dependency aware"
    HIERARCHY = "hierarchical"


class Status(StrEnum):
    SUPPORTED = "supported"
    MIXED = "mixed"
    AMBIGUOUS = "ambiguous"
    INSUFFICIENT = "insufficient evidence"
    UNKNOWN = "unknown"
    IDENTITY = "unresolved identity"
    RIGHTS = "rights restricted"
    REVIEW = "review required"


class Support(StrEnum):
    LEGACY = "dependency units"
    ORDINAL = "observed or corroborated"
    WITNESSES = "bounded witnesses"


class Fallback(StrEnum):
    STRICT = "first mapped tier"
    FIRST = "first eligible tier"
    GUARDED = "compatible first eligible tier"


@dataclass(frozen=True, slots=True)
class Policy:
    version: str = "2c-2"
    method: Method = Method.HIERARCHY
    fine_minimum: int = 2
    support: Support = Support.ORDINAL
    fallback: Fallback = Fallback.GUARDED
    projection: Projection = AUTHORED
    review_revision: str = "review-1"
    as_of: date | None = None
    search_budget: int = 4096

    def __post_init__(self):
        label(self.version)
        label(self.review_revision)
        require(type(self.method) is Method and type(self.fine_minimum) is int
                and self.fine_minimum > 0 and type(self.support) is Support
                and type(self.fallback) is Fallback and type(self.projection) is Projection
                and type(self.search_budget) is int and 0 < self.search_budget <= 100000
                and (self.as_of is None or type(self.as_of) is date), "invalid policy")
        require((self.version == "2c-1") == (self.support is Support.LEGACY),
                "reserved comparison version")
        if self.support is Support.LEGACY:
            require(self.projection == AUTHORED and self.fallback is Fallback.STRICT
                    and self.fine_minimum == 2, "invalid baseline configuration")

    @classmethod
    def baseline(cls, method):
        return cls("2c-1", method, support=Support.LEGACY, fallback=Fallback.STRICT)


@dataclass(frozen=True, slots=True)
class ReviewVeto:
    """Separately authorized safety or identity judgment, independent of provider rows."""
    subject: Identity
    reviewer: str
    reason: str

    def __post_init__(self):
        require(type(self.subject) is Identity and self.subject.kind in (Kind.ARTIST, Kind.RECORDING),
                "invalid review scope")
        label(self.reviewer)
        label(self.reason)


@dataclass(frozen=True, slots=True)
class Attempt:
    level: Level
    candidates: tuple[Genre, ...]
    reason: str
    support: tuple[tuple[Genre, tuple[int, ...]], ...] = ()


@dataclass(frozen=True, slots=True)
class Contribution:
    evidence: Attribution | None
    mapping: MappingResult | None
    trace: Trace
    disposition: str
    propagated: tuple[Genre, ...] = ()


@dataclass(frozen=True, slots=True)
class Explanation:
    observations: tuple[Contribution, ...]
    reviews: tuple[PairReview, ...]
    support: tuple[tuple[Genre, tuple[int, ...]], ...]
    reasons: tuple[str, ...]
    attempts: tuple[Attempt, ...] = ()
    ledger: Ledger | None = None
    review_veto: ReviewVeto | None = None


@dataclass(frozen=True, slots=True)
class Result:
    subject: Identity
    status: Status
    primary: Genre | None
    alternatives: tuple[Genre, ...]
    broad: tuple[Genre, ...]
    fine: tuple[Genre, ...]
    level: Level | None
    complete: bool
    policy: Policy
    taxonomy: str
    vocabulary: str
    explanation: Explanation
    intermediate: tuple[Genre, ...] = ()

    @property
    def projection(self):
        return self.policy.projection.version

    @property
    def selected(self):
        return ((self.primary,) if self.primary else ()) + self.alternatives

    @property
    def fallback(self):
        return self.level is not None and self.level not in (Level.DIRECT, Level.CAREER)


def depths(index, selected):
    return tuple(project(index, selected, cut) for cut in CUTS)


def witnesses(members, ledger, policy):
    """Return certified witnesses and a search-incomplete flag, never a maximum claim.

    fine_minimum gates fine answers. WITNESSES ranks up to triples by default,
    even when a larger compatible set exists. ORDINAL stops at a pair.
    """
    best = (min(members),)
    for i, j in ledger.independent:
        if i in members and j in members and ledger.compatible(i, j):
            if len(best) == 1 or (i, j) < best:
                best = (i, j)
    if len(best) == 1 or policy.support is Support.ORDINAL:
        return best, policy.fine_minimum > 2 and len(best) == 2
    remaining = policy.search_budget
    ranking_limit = min(8, max(3, policy.fine_minimum))
    for size in range(3, ranking_limit + 1):
        for group in combinations(sorted(members), size):
            if remaining == 0:
                return best, True
            remaining -= 1
            if all(ledger.compatible(i, j) for i, j in combinations(group, 2)):
                best = group
                break
        else:
            return best, False
    return best, policy.fine_minimum > len(best)


def score(entries, graph, index, ledger, policy, ancestors):
    members = defaultdict(set)
    propagation = {}
    for entry in entries:
        g = entry.mapping.candidates[0]
        if g not in ancestors:
            ancestors[g] = graph.ancestors(g)
        anchors = {node for cut in CUTS for node in index[g, cut][0]}
        if policy.support is Support.LEGACY:
            anchors = {g, *ancestors[g]}
        if policy.method is not Method.HIERARCHY:
            anchors.intersection_update((g,))
        propagation[g] = tuple(sorted(anchors))
        for node in anchors:
            members[node].add(entry.trace.unit)
    support, eligible, notes = {}, {}, set()
    for g, ids in members.items():
        if policy.support is Support.LEGACY:
            group, unresolved = tuple(sorted(ids)), False
        else:
            group, unresolved = witnesses(ids, ledger, policy)
        support[g] = group
        if unresolved:
            notes.add("bounded witness sufficiency unresolved"
                      if g in policy.projection.fine and len(group) < policy.fine_minimum
                      else "bounded ranking incomplete")
        if g in policy.projection.fine and len(group) < policy.fine_minimum:
            notes.add("fine support below minimum")
        else:
            eligible[g] = 1 if policy.method is Method.PRIORITY else len(group)
    best = max(eligible.values(), default=0)
    leaders = {g for g, strength in eligible.items() if strength == best}
    redundant = set()
    for g in leaders:
        if g not in ancestors:
            ancestors[g] = graph.ancestors(g)
        redundant.update(ancestors[g])
    selected = tuple(sorted(leaders - redundant))
    if len(set(propagation) - redundant) > 1:
        notes.add("competing mapped labels")
    if any(index[g, "broad"][1] for g in propagation):
        notes.add("missing broad projection on at least one path")
    if any(not targets for targets in propagation.values()):
        notes.add("no permitted anchor")
    if selected and any(g not in propagation for g in selected):
        notes.add("reduced specificity through reviewed ancestors")
    return selected, tuple(sorted(support.items())), propagation, sorted(notes)


def diverse(entries, *, periods):
    """Require distinct groups and distinct subjects in comparable namespaces."""
    groups = {x.evidence.group for x in entries}
    subjects = {x.evidence.row.subject for x in entries}
    if (len(groups) < 2 or len({g.namespace for g in groups}) != 1
            or len(subjects) < 2 or len({s.namespace for s in subjects}) != 1):
        return False
    if periods:
        # Conflicting period assignments for one group cannot prove breadth.
        dates = defaultdict(set)
        for x in entries:
            dates[x.evidence.group].add(x.evidence.period)
        return len({next(iter(v)) for v in dates.values() if len(v) == 1}) >= 2
    return True


def choose_level(by_level, career):
    if not career:
        return next((level for level in RECORDING if by_level[level]), None)
    if by_level[Level.CAREER]:
        return Level.CAREER
    styles = by_level[Level.STYLE]
    if len({x.trace.unit for x in styles}) >= 2:
        return Level.STYLE
    if diverse(by_level[Level.PERIOD], periods=True):
        return Level.PERIOD
    if diverse(by_level[Level.SAMPLE], periods=False):
        return Level.SAMPLE
    if any(by_level.values()):
        return Level.PARTIAL
    return None


def classify(subject: Identity, vocabulary: Vocabulary, rows: tuple[Attribution, ...] = (),
             *, verified: bool, reviews: tuple[PairReview, ...] = (),
             policy: Policy = Policy(), complete: bool = False,
             scopes: tuple[FamilyReview, ...] = (),
             review_veto: ReviewVeto | None = None) -> Result:
    require(type(subject) is Identity and subject.kind in (Kind.ARTIST, Kind.RECORDING)
            and type(verified) is bool and type(complete) is bool
            and type(vocabulary) is Vocabulary and type(policy) is Policy, "invalid request")
    sequence(rows, Attribution)
    require(review_veto is None or type(review_veto) is ReviewVeto
            and review_veto.subject == subject, "wrong veto scope")
    require(all(r.target == subject for r in rows), "wrong target")
    graph = vocabulary.graph
    index = policy.projection.bind(graph)
    career = subject.kind is Kind.ARTIST
    ledger, traces = build(rows, reviews, career, policy.review_revision, scopes, policy.as_of)
    legacy = policy.support is Support.LEGACY
    if legacy:
        require(not scopes and not any(x.derived_from for x in rows), "unsupported baseline facts")
        traces = legacy_lineage(rows, reviews, career)
    observations, reasons, attempts = [], list(ledger.conflicts), []
    by_level = defaultdict(list)
    denied = set()
    for item, trace in zip(rows, traces):
        row = item.row
        mapping = None
        if not verified:
            disposition = "unverified identity"
        elif not item.permitted:
            denied.add(item.level)
            disposition = "restricted"
        elif item.level is Level.CONTEXT:
            disposition = "context"
        else:
            mapping = vocabulary.lookup(row.origin.source, row.origin.version, row.raw,
                                        item.language, item.context)
            disposition = mapping.outcome.value
        entry = Contribution(item if item.permitted else None, mapping, trace, disposition)
        observations.append(entry)
        if mapping and mapping.outcome is Outcome.MAPPED:
            by_level[item.level].append(entry)

    selected, support, level = (), (), None
    veto = review_veto is not None or any(x.permitted and x.veto for x in rows)
    if veto:
        reasons.append("explicit review veto")
    blocked = False
    earlier = []
    ancestors = {}
    chosen, propagation = (), {}
    tiers = CAREER if career else RECORDING
    if legacy:
        original = choose_level(by_level, career)
        # The comparison policy cannot skip a denied higher tier either.
        barrier = next((t for t in tiers if t in denied or t == original), None)
        tiers = (barrier,) if barrier else ()
        if barrier is not None and barrier != original:
            blocked = True
            attempts.append(Attempt(barrier, (), "rights veto"))
            tiers = ()
    for tier in tiers if verified and not veto else ():
        entries = by_level[tier]
        # A denied tier needs an answer from its own permitted observations.
        # Repurposing an earlier failed tier is allowed only without that barrier.
        if tier is Level.PARTIAL and tier not in denied:
            entries = [e for group in CAREER[1:] for e in by_level[group]]
        candidates = tuple(sorted({e.mapping.candidates[0] for e in entries}))
        if not entries:
            if tier in denied:
                blocked = True
                attempts.append(Attempt(tier, (), "rights veto"))
                break
            attempts.append(Attempt(tier, (), "no usable mapping"))
            continue
        if not legacy:
            rejection = None
            if tier is Level.STYLE:
                group, _ = witnesses({e.trace.unit for e in entries}, ledger, policy)
                if len(group) < 2:
                    rejection = "descriptions lack independent pair"
            if tier in (Level.PERIOD, Level.SAMPLE) and not diverse(entries, periods=tier is Level.PERIOD):
                rejection = "insufficient career breadth"
            if rejection:
                attempts.append(Attempt(tier, candidates, rejection))
                if tier in denied:
                    blocked = True
                    attempts.append(Attempt(tier, candidates, "rights veto"))
                    break
                continue
        answer, evidence, paths, notes = score(entries, graph, index, ledger, policy, ancestors)
        reasons.extend(notes)
        if answer and earlier and policy.fallback is Fallback.GUARDED:
            branches = [set(project(index, (g,), "broad")) for g in answer]
            if any(not branch.intersection(prior) for prior in earlier for branch in branches):
                attempts.append(Attempt(tier, candidates, "incompatible or unknown branch", evidence))
                veto = True
                break
        if answer or (policy.fallback is Fallback.STRICT and tier not in denied):
            selected, support, level = answer, evidence, tier
            chosen, propagation = entries, paths
            attempts.append(Attempt(tier, candidates, "selected" if answer else "strict abstention",
                                    evidence))
            break
        if tier in denied:
            attempts.append(Attempt(tier, candidates, "rights veto", evidence))
            blocked = True
            break
        attempts.append(Attempt(tier, candidates, "insufficient support or projection", evidence))
        earlier.append(set(project(index, candidates, "broad")))

    active = {id(e) for e in chosen}
    seen = set()
    for i, entry in enumerate(observations):
        if not entry.mapping or entry.mapping.outcome is not Outcome.MAPPED:
            continue
        if id(entry) not in active:
            observations[i] = replace(entry, disposition="outside selected tier")
            continue
        genre = entry.mapping.candidates[0]
        key = genre, entry.trace.unit
        disposition = "suppressed within unit" if key in seen else "eligible"
        seen.add(key)
        observations[i] = replace(entry, disposition=disposition,
                                  propagated=tuple(x for x in propagation[genre] if x != genre))

    if level is Level.PARTIAL:
        reasons.append("insufficient independent or diverse career evidence")
    if career and level is not Level.CAREER:
        reasons.append("whole-career coverage unverified")
    outcomes = {x.mapping.outcome for x in observations if x.mapping}
    if Outcome.AMBIGUOUS in outcomes:
        reasons.append("ambiguous labels withheld")
    if selected:
        status = Status.SUPPORTED if len(selected) == 1 else Status.MIXED
        reasons.append("highest eligible support" if len(selected) == 1 else
                       "tied labels retained without predominance")
    elif not verified:
        status = Status.IDENTITY
    elif veto:
        status = Status.REVIEW
    elif blocked or rows and all(not x.permitted for x in rows):
        status = Status.RIGHTS
    elif Outcome.INVALID in outcomes:
        status = Status.REVIEW
    elif Outcome.AMBIGUOUS in outcomes:
        status = Status.AMBIGUOUS
    else:
        status = Status.INSUFFICIENT if rows else Status.UNKNOWN
    if not selected:
        reasons.append(status.value)
    broad, intermediate, fine = depths(index, selected)
    explanation = Explanation(tuple(observations), reviews, support, tuple(dict.fromkeys(reasons)),
                              tuple(attempts), ledger, review_veto)
    full = (verified and complete and bool(selected) and (not career or level is Level.CAREER)
            and not ledger.conflicts and all(x.mapping and x.mapping.outcome is Outcome.MAPPED
                                             for x in observations))
    return Result(subject, status, selected[0] if len(selected) == 1 else None,
                  selected if len(selected) > 1 else (), broad, fine, level, full,
                  policy, graph.version, vocabulary.version, explanation, intermediate)


@dataclass(frozen=True, slots=True)
class Correction:
    """A genre choice asserts independently authorized knowledge under the reviewer's reason.

    It changes only the session decision and grants no access to provider evidence.
    """
    subject: Identity
    taxonomy: str
    reviewer: str
    reason: str
    choice: Genre | Status
    projection: str = AUTHORED.version

    def __post_init__(self):
        for value in (self.taxonomy, self.reviewer, self.reason, self.projection):
            label(value)
        require(type(self.subject) is Identity and self.subject.kind in (Kind.ARTIST, Kind.RECORDING)
                and (type(self.choice) is Genre or type(self.choice) is Status
                     and self.choice in (Status.UNKNOWN, Status.REVIEW)), "invalid correction")


@dataclass(frozen=True, slots=True)
class Decision:
    automatic: Result
    edit: Correction | None
    effective: Result


def correct(result: Result, graph: Taxonomy, edit: Correction | None = None) -> Decision:
    require(type(result) is Result and type(graph) is Taxonomy and graph.version == result.taxonomy
            and result.level is not Level.MANUAL, "expected original classification")
    if edit is None:
        return Decision(result, None, result)
    require(type(edit) is Correction and edit.subject == result.subject
            and edit.projection == result.projection and edit.taxonomy == graph.version
            and result.status is not Status.IDENTITY,
            "unresolved or stale correction")
    choice = edit.choice
    primary = choice if isinstance(choice, Genre) else None
    require(not primary or (result.explanation.review_veto is None and not any(
        x.evidence and x.evidence.veto for x in result.explanation.observations)),
        "resolve safety or identity veto before assigning a genre")
    index = result.policy.projection.bind(graph)
    require(not primary or primary in graph.parents and any(
        primary in getattr(result.policy.projection, cut) for cut in CUTS), "unknown anchor")
    broad, intermediate, fine = depths(index, (primary,) if primary else ())
    reasons = (edit.reviewer, edit.reason)
    if primary and result.status is Status.RIGHTS:
        reasons += ("independent manual assertion, provider restrictions unchanged",)
    effective = replace(result, intermediate=intermediate, primary=primary, alternatives=(),
                        broad=broad, fine=fine,
                        status=Status.SUPPORTED if primary else choice, level=Level.MANUAL,
                        complete=False, explanation=Explanation((), (), (), reasons))
    return Decision(result, edit, effective)
