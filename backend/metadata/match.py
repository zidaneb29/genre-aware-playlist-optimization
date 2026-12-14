"""Fixed points rank observations. Gates independently control acceptance."""
from dataclasses import dataclass
from enum import StrEnum
import re

from backend.domain import require
from .catalog import Batch, Catalog, Scope, State, loose, strict
from .model import Artist, Candidate, Identity, Observation


class Outcome(StrEnum):
    ACCEPTED = "accepted"
    PROVISIONAL = "provisional"
    AMBIGUOUS = "ambiguous"
    CONFLICT = "conflicting evidence"
    EMPTY = "no candidate"
    INSUFFICIENT = "insufficient evidence"
    UNSUPPORTED = "unsupported input"
    INVALID = "invalid input"
    UNAVAILABLE = "retrieval unavailable"
    RESTRICTED = "rights restricted"


@dataclass(frozen=True, slots=True)
class Policy:
    version: str = "2b-1"
    minimum: int = 12
    margin: int = 3
    tolerance_ms: int = 3000

    def __post_init__(self):
        require(type(self.version) is str and bool(self.version.strip()) and all(
            type(n) is int and n > 0 for n in (self.minimum, self.margin, self.tolerance_ms)),
            "invalid thresholds")


@dataclass(frozen=True, slots=True)
class Comparison:
    candidate: Candidate
    points: tuple[tuple[str, int | None], ...]
    conflicts: tuple[str, ...]
    review: tuple[str, ...]

    @property
    def score(self):
        return sum(n or 0 for _, n in self.points)


@dataclass(frozen=True, slots=True)
class Decision:
    outcome: Outcome
    reason: str
    ranked: tuple[Comparison, ...] = ()
    retrieval: State | None = None
    scope: Scope | None = None

    @property
    def selected(self) -> Observation | None:
        if self.outcome is Outcome.ACCEPTED:
            return self.ranked[0].candidate.data
        return None


def contradicts(a: Identity | None, b: Identity | None) -> bool:
    return bool(a and b and a.namespace == b.namespace and a != b)


def spelling(a: Artist, b: Artist) -> int:
    if {strict(x) for x in (a.name, *a.aliases)}.intersection(
            strict(x) for x in (b.name, *b.aliases)):
        return 2
    return int(bool(loose(a.name)) and loose(a.name) == loose(b.name))


def performance(version: str) -> str:
    """Keep performance qualifiers even when a remaster is also indicated."""
    return re.sub(r"\b(?:\d{4}\s+)?remaster(?:ed)?(?:\s+\d{4})?\b", "",
                  strict(version)).strip(" ()[]-–—")


def compare(q: Observation, candidate: Candidate, policy: Policy = Policy()) -> Comparison:
    c = candidate.data
    veto, review = [], []
    points = {}

    def agreement(name, a, b, weight=1):
        points[name] = None if a is None or b is None else weight if a == b else 0

    for name in ("recording", "primary", "work"):
        a, b = getattr(q, name), getattr(c, name)
        agreement(name, a, b, {"recording": 6, "primary": 4}.get(name, 1))
        if contradicts(a, b):
            veto.append(name)
    for name in ("recording", "primary"):
        if not points[name]:
            review.append(name)
    points["name"] = spelling(q.credits[0], c.credits[0]) if q.credits and c.credits else None
    if points["name"] != 2:
        review.append("credit spelling")
    points["guests"] = None
    if q.credits[1:] or c.credits[1:]:
        guests = list(zip(q.credits[1:], c.credits[1:]))
        if any(contradicts(a.identity, b.identity) for a, b in guests):
            veto.append("guest order")
        if len(q.credits) != len(c.credits) or not all(
                a.identity and a.identity == b.identity and spelling(a, b) == 2
                for a, b in guests):
            review.append("additional credits")
        else:
            points["guests"] = 1
    agreement("title", strict(q.title) if q.title else None,
              strict(c.title) if c.title else None, 3)
    if not points["title"]:
        review.append("title or qualifier")
    agreement("version", strict(q.version) if q.version else None,
              strict(c.version) if c.version else None, 2)
    if points["version"] == 0:
        if len({performance(v) for v in (q.version, c.version)} - {""}) < 2:
            review.append("remaster requires review")
        else:
            veto.append("version")
    elif bool(q.version) != bool(c.version):
        review.append("missing version")
    agreement("isrc", q.isrc, c.isrc, 2)
    if points["isrc"] == 0:
        review.append("ISRC")
    points["duration"] = None
    if q.duration_ms and c.duration_ms and q.reliable and c.reliable:
        points["duration"] = 2 if abs(q.duration_ms - c.duration_ms) <= policy.tolerance_ms else 0
        if not points["duration"]:
            veto.append("duration")
    for name in ("track", "release", "group", "edition", "released"):
        agreement(name, getattr(q.context, name), getattr(c.context, name))
    return Comparison(candidate, tuple(points.items()), tuple(veto), tuple(review))


def relationship_issue(query: Observation, ranked: tuple[Comparison, ...],
                       recording: Identity, policy: Policy = Policy()) -> str | None:
    """Check functional relationships only for the proposed identity."""
    rows = [r.candidate.data for r in ranked if r.candidate.data.recording == recording]
    tracks = {row.context.track for row in rows if row.context.track}
    if query.context.track:
        tracks.add(query.context.track)
    if any(r.candidate.data.context.track in tracks and r.candidate.data.recording != recording
           for r in ranked):
        return "competing recordings for release track"
    durations = [row.duration_ms for row in rows if row.reliable and row.duration_ms is not None]
    if durations and max(durations) - min(durations) > policy.tolerance_ms:
        return "inconsistent reliable recording durations"
    versions = {performance(row.version) for row in rows if row.version}
    if len(versions - {""}) > 1:
        return "inconsistent recording versions"
    owners = {}
    for row in [query, *rows]:
        track, release = row.context.track, row.context.release
        if track and release:
            key = track, release.namespace
            if owners.setdefault(key, release) != release:
                return "competing releases for release track"
    assertions = {}
    for row in rows:
        facts = [("work", row.work)]
        facts.extend((f"credit {i}", a.identity) for i, a in enumerate(row.credits))
        for field, identity in facts:
            if identity and assertions.setdefault(field, identity) != identity:
                return f"inconsistent recording {field}"
    return None


def adjudicate(query: Observation, batch: Batch, policy: Policy = Policy()) -> Decision:
    ranked = tuple(sorted((compare(query, c, policy) for c in batch.rows),
                          key=lambda r: (bool(r.conflicts), -r.score, repr(r.candidate))))

    def result(status, reason):
        return Decision(status, reason, ranked, batch.state, batch.scope)

    if batch.state in (State.UNAVAILABLE, State.RESTRICTED):
        return result(Outcome(batch.state.value), batch.state.value)
    if batch.state is State.TRUNCATED:
        return result(Outcome.AMBIGUOUS, "candidate list truncated")
    if not ranked:
        return result(Outcome.EMPTY, "no indexed result")
    best = ranked[0]
    if issue := relationship_issue(query, ranked, best.candidate.data.recording, policy):
        return result(Outcome.CONFLICT, issue)
    if best.conflicts:
        return result(Outcome.CONFLICT, ", ".join(best.conflicts))
    differing = False
    for other in ranked[1:]:
        if other.candidate.data.recording == best.candidate.data.recording:
            if other.conflicts:
                return result(Outcome.CONFLICT, "inconsistent catalog identity")
            differing |= other.review != best.review
        elif not other.conflicts and best.score - other.score < policy.margin:
            return result(Outcome.AMBIGUOUS, "competing recordings")
    if differing:
        return result(Outcome.PROVISIONAL, "incomplete or differing observations")
    if not query.title or not query.credits or best.score < policy.minimum:
        return result(Outcome.INSUFFICIENT, "missing corroboration")
    if best.review:
        return result(Outcome.PROVISIONAL, ", ".join(best.review))
    return result(Outcome.ACCEPTED, "verified IDs and compatible credits and title")


def resolve(query: Observation, catalog: Catalog, policy: Policy = Policy()) -> Decision:
    if type(query) is not Observation:
        return Decision(Outcome.INVALID, "invalid observation")
    if not (query.title or query.credits or query.recording or query.isrc):
        return Decision(Outcome.INSUFFICIENT, "no search keys")
    try:
        batch = catalog.find(query)
    except OSError:
        batch = Batch(State.UNAVAILABLE)
    return adjudicate(query, batch, policy)
