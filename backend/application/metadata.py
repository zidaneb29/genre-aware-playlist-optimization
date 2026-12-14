"""Session-only resolution of explicitly verified synthetic snapshot identifiers."""
from collections import Counter
from dataclasses import dataclass, replace
from enum import StrEnum

from backend.domain import Item, Key, Snapshot, require
from backend.metadata.catalog import Catalog, Scope, State, loose
from backend.metadata.match import Comparison, Decision, Outcome, compare, relationship_issue, resolve
from backend.metadata.model import Artist, Identity, Kind, Observation


class Action(StrEnum):
    ARTIST = "select artist"
    RECORDING = "select recording"
    REJECT = "reject recording"
    HOLD = "retain unresolved"
    OVERRIDE = "override verified recording or contradiction"
    OVERRIDE_ARTIST = "override verified artist"


@dataclass(frozen=True, slots=True)
class Correction:
    key: Key
    action: Action
    target: Identity | None = None
    acknowledged: bool = False
    justification: str = ""

    def __post_init__(self):
        require(type(self.key) is Key and type(self.action) is Action, "invalid scope")
        override = self.action in (Action.OVERRIDE, Action.OVERRIDE_ARTIST)
        require(type(self.acknowledged) is bool and type(self.justification) is str
                and self.acknowledged == override and (not override or self.justification.strip()),
                "override requires acknowledgement and justification")
        if self.action is Action.HOLD:
            require(self.target is None, "unexpected target")
        else:
            kind = Kind.ARTIST if self.action in (Action.ARTIST, Action.OVERRIDE_ARTIST) else Kind.RECORDING
            require(type(self.target) is Identity and self.target.kind is kind, "wrong target")


class Effect(StrEnum):
    AUTOMATIC = "unchanged automatic result"
    SELECTED = "selected candidate"
    RESOLVED = "resolved competition"
    OVERRIDDEN = "explicit override"
    REJECTED = "rejected candidate"
    HELD = "left unresolved"
    ARTIST = "selected artist"


@dataclass(frozen=True, slots=True)
class Link:
    key: Key
    original: Observation | None
    decision: Decision
    artist: Identity | None
    recording: Identity | None
    correction: Correction | None
    effect: Effect = Effect.AUTOMATIC
    reviewed: tuple[Comparison, ...] = ()


@dataclass(frozen=True, slots=True)
class Assessment:
    confirmed: int
    unresolved: tuple[Key, ...]
    possible: tuple[Key, ...]
    mixed_namespaces: bool
    name_or_candidate_hints: tuple[Key, ...]

    @property
    def complete(self) -> bool:
        return not (self.unresolved or self.possible or self.mixed_namespaces)


@dataclass(frozen=True, slots=True)
class Report:
    links: tuple[Link, ...]
    catalog_count: int
    searches: int

    def assess(self, artist: Identity) -> Assessment:
        require(type(artist) is Identity and artist.kind is Kind.ARTIST, "expected artist")
        ids = {x.recording for x in self.links if x.artist == artist and x.recording}
        counts = Counter(i.namespace for i in ids)
        unresolved, possible, hints = [], [], []
        names = set()
        for link in self.links:
            for row in (link.original, *(r.candidate.data for r in link.decision.ranked)):
                if row and row.primary == artist:
                    credit = row.credits[0]
                    names.update(loose(x) for x in (credit.name, *credit.aliases))
        mixed = len(counts) > 1
        for link in self.links:
            if link.decision.outcome is Outcome.UNSUPPORTED:
                continue
            if link.artist == artist:
                if not link.recording:
                    unresolved.append(link.key)
                continue
            rows = [r.candidate.data for r in link.decision.ranked
                    if link.original and r.candidate.data.recording == link.original.recording]
            primaries = {r.primary for r in rows}
            if link.artist:
                if link.artist.namespace != artist.namespace:
                    mixed = True
                elif (artist not in primaries or link.effect in
                      (Effect.ARTIST, Effect.OVERRIDDEN)):
                    continue
            elif (link.decision.scope is Scope.EXACT and link.decision.retrieval is State.OK
                  and len(primaries) == 1 and None not in primaries and artist not in primaries
                  and next(iter(primaries)).namespace == artist.namespace
                  and link.decision.outcome is not Outcome.CONFLICT):
                continue
            possible.append(link.key)
            if (any(r.candidate.data.primary == artist for r in link.decision.ranked)
                    or link.original and link.original.credits
                    and loose(link.original.credits[0].name) in names):
                hints.append(link.key)
        return Assessment(max(counts.values(), default=0), tuple(unresolved), tuple(possible),
                          mixed, tuple(hints))

    def distinct(self, artist: Identity) -> int | None:
        result = self.assess(artist)
        return result.confirmed if result.complete else None


def observe(item: Item, namespace: str) -> Observation:
    def identity(kind, value):
        return Identity(kind, namespace, value) if value is not None else None

    return Observation(item.title, tuple(Artist(a.name, identity(Kind.ARTIST, a.identity))
                                         for a in item.artists),
                       identity(Kind.RECORDING, item.recording))


def inspect(snapshot: Snapshot, catalog: Catalog, *, verified_namespace: str,
            corrections: tuple[Correction, ...] = ()) -> Report:
    """Supply only verified IDs. Omit an override to reverse it on the same snapshot."""
    require(type(corrections) is tuple and all(type(x) is Correction for x in corrections),
            "invalid corrections")
    overrides = {x.key: x for x in corrections}
    require(len(overrides) == len(corrections) and overrides.keys() <= set(snapshot.keys),
            "duplicate or stale correction")
    cache, links, catalogs = {}, [], set()
    extra_searches = 0
    for slot in snapshot.slots:
        item, key = slot.item, slot.key
        edit = overrides.get(key)
        if item.catalog and item.kind == "track":
            catalogs.add(item.catalog)
        if item.local or not item.movable:
            require(edit is None, "protected slot")
            reason = "local file" if item.local else "unsupported or unavailable"
            links.append(Link(key, None, Decision(Outcome.UNSUPPORTED, reason), None, None, None))
            continue
        try:
            query = observe(item, verified_namespace)
        except ValueError:
            require(edit is None, "invalid input")
            links.append(Link(key, None, Decision(Outcome.INVALID, "invalid ID"), None, None, None))
            continue
        # Without a recording ID only reuse identical metadata on the same catalog item.
        token = (query, None if query.recording else item.catalog)
        if token not in cache:
            cache[token] = resolve(query, catalog)
        decision = cache[token]
        artist = query.primary
        recording = decision.selected.recording if decision.selected else None
        effect = Effect.AUTOMATIC
        reviewed = ()
        if edit:
            if edit.action is Action.HOLD:
                recording = None
                effect = Effect.HELD
            elif edit.action in (Action.ARTIST, Action.OVERRIDE_ARTIST):
                require(query.credits, "no first credit")
                incompatible = any(r.candidate.data.primary not in (None, edit.target)
                                   for r in decision.ranked
                                   if r.candidate.data.recording == query.recording)
                require(edit.acknowledged or (artist in (None, edit.target) and not incompatible),
                        "verified artist override required")
                if artist != edit.target:
                    recording = None
                artist = edit.target
                effect = Effect.OVERRIDDEN if edit.acknowledged else Effect.ARTIST
            else:
                reviewed = decision.ranked
                if edit.action is Action.OVERRIDE and query.recording != edit.target:
                    # Retrieve the proposed replacement, compare against the original assertions.
                    replacement = resolve(replace(query, recording=edit.target), catalog)
                    extra_searches += 1
                    require(replacement.retrieval is State.OK, "incomplete replacement")
                    reviewed = tuple(compare(query, r.candidate) for r in replacement.ranked)
                options = [r for r in reviewed if r.candidate.data.recording == edit.target]
                require(bool(options), "unknown candidate")
                if edit.action is Action.REJECT:
                    effect = Effect.REJECTED
                    if recording == edit.target:
                        recording = None
                else:
                    require(decision.retrieval is State.OK, "incomplete retrieval")
                    require(artist is not None and all(r.candidate.data.primary == artist for r in options),
                            "incompatible primary")
                    hard = (query.recording not in (None, edit.target)
                            or any(r.conflicts for r in options)
                            or relationship_issue(query, reviewed, edit.target))
                    require(not hard or edit.acknowledged, "explicit override required")
                    effect = (Effect.OVERRIDDEN if edit.acknowledged else
                              Effect.RESOLVED if decision.outcome is Outcome.AMBIGUOUS
                              else Effect.SELECTED)
                    recording = edit.target
        links.append(Link(key, query, decision, artist, recording, edit, effect, reviewed))
    return Report(tuple(links), len(catalogs), len(cache) + extra_searches)
