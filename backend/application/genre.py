"""Attach decisions to the original effective links without changing their order."""
from collections import defaultdict
from dataclasses import dataclass

from backend.domain import require
from backend.genre.classify import Correction, Decision, Policy, ReviewVeto, classify, correct
from backend.genre.evidence import Attribution, Level, PairReview
from backend.genre.mapping import Vocabulary
from backend.genre.provenance import FamilyReview
from backend.genre.taxonomy import sequence
from backend.metadata.match import Outcome
from backend.metadata.model import Identity, Kind
from .metadata import Assessment, Link, Report


@dataclass(frozen=True, slots=True)
class Evidence:
    subject: Identity
    rows: tuple[Attribution, ...]
    reviews: tuple[PairReview, ...] = ()
    complete: bool = False
    scopes: tuple[FamilyReview, ...] = ()
    review_veto: ReviewVeto | None = None

    def __post_init__(self):
        sequence(self.rows, Attribution)
        sequence(self.reviews, PairReview)
        sequence(self.scopes, FamilyReview)
        require(self.review_veto is None or type(self.review_veto) is ReviewVeto
                and self.review_veto.subject == self.subject, "invalid veto scope")
        require(type(self.subject) is Identity and self.subject.kind in (Kind.ARTIST, Kind.RECORDING)
                and type(self.complete) is bool
                and all(r.target == self.subject for r in self.rows), "invalid packet")


@dataclass(frozen=True, slots=True)
class Occurrence:
    link: Link
    assessment: Assessment | None
    genre: Decision | None
    reason: str


def membership_index(report: Report) -> dict[Identity, Report]:
    """Partition only if assess would skip every other artist unconditionally."""
    groups = defaultdict(list)
    namespaces = set()
    for link in report.links:
        if link.artist is None:
            return {}
        namespaces.add(link.artist.namespace)
        if len(namespaces) > 1 or any(
                link.original and r.candidate.data.recording == link.original.recording
                and r.candidate.data.primary not in (None, link.artist)
                for r in link.decision.ranked):
            return {}
        groups[link.artist].append(link)
    return {a: Report(tuple(links), report.catalog_count, report.searches)
            for a, links in groups.items()}


def evaluate(report: Report, vocabulary: Vocabulary, evidence: tuple[Evidence, ...] = (),
             edits: tuple[Correction, ...] = (), policy: Policy = Policy()) -> tuple[Occurrence, ...]:
    """Report must come from inspect with verified namespaces, never provisional IDs."""
    require(type(report) is Report and type(vocabulary) is Vocabulary
            and type(policy) is Policy, "invalid evaluation request")
    sequence(evidence, Evidence)
    sequence(edits, Correction)
    packets = {p.subject: p for p in evidence}
    changes = {c.subject: c for c in edits}
    require(len(packets) == len(evidence) and len(changes) == len(edits), "duplicate scope")
    assessments, decisions, output = {}, {}, []
    indexed = membership_index(report)
    recordings = defaultdict(set)
    owners = defaultdict(set)
    for link in report.links:
        if link.artist and link.recording:
            recordings[link.artist].add(link.recording)
            owners[link.recording].add(link.artist)
    for link in report.links:
        artist = link.artist
        if link.decision.outcome is Outcome.UNSUPPORTED or not artist:
            reason = (link.decision.reason if link.decision.outcome is Outcome.UNSUPPORTED
                      else "unresolved artist membership")
            output.append(Occurrence(link, None, None, reason))
            continue
        if artist not in assessments:
            assessments[artist] = indexed.get(artist, report).assess(artist)
        assessment = assessments[artist]
        if assessment.confirmed >= 2:
            target, reason = artist, "confirmed recurring"
        elif assessment.complete and assessment.confirmed == 1:
            target, reason = next(iter(recordings[artist])), "confirmed singleton"
            if len(owners[target]) != 1:
                output.append(Occurrence(link, assessment, None, "conflicting primary artists"))
                continue
        else:
            reason = ("mixed namespaces" if assessment.mixed_namespaces else
                      "possible additional members" if assessment.possible else
                      "uncertain distinctness")
            output.append(Occurrence(link, assessment, None, reason))
            continue
        if target not in decisions:
            packet = packets.get(target, Evidence(target, ()))
            require(all(r.row.subject == artist for r in packet.rows
                        if r.permitted and r.level is Level.ARTIST), "wrong artist proxy")
            automatic = classify(target, vocabulary, packet.rows, verified=True,
                                 reviews=packet.reviews, policy=policy, complete=packet.complete,
                                 scopes=packet.scopes, review_veto=packet.review_veto)
            decisions[target] = correct(automatic, vocabulary.graph, changes.get(target))
        output.append(Occurrence(link, assessment, decisions[target], reason))
    require(changes.keys() <= decisions.keys(), "unused correction")
    return tuple(output)
