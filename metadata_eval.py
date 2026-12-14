"""Authored challenges and cost probes. Never loads real target manifests."""
from collections import Counter
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from dataclasses import replace
from difflib import SequenceMatcher
import platform
from time import perf_counter
import tracemalloc

from backend.application.metadata import Action, Correction, inspect
from backend.domain import Credit, Item, Revision, Snapshot
from backend.metadata.catalog import Batch, Offline, State, strict, loose
from backend.metadata.match import adjudicate, Outcome, resolve
from backend.metadata.model import Artist, Candidate, Context, Identity, Kind, Observation
from backend.metadata.history import History, Status
from research.history import FILES, setup


def record(n=1, artist=1):
    primary = Artist(f"Sól {artist}", Identity(Kind.ARTIST, "demo", f"a{artist}"),
                     ("星野", "Sol Norte") if artist == 1 else ())
    return Observation(f"Tide {n}", (primary,), Identity(Kind.RECORDING, "demo", f"r{n}"),
                       180000)


def catalog(*rows, limit=64):
    return Offline([Candidate(row, "authored") for row in rows], limit)


class Stopped:
    def find(self, query):
        return Batch(State.UNAVAILABLE)


def cases():
    a = record()
    b = replace(record(2), title=a.title)
    twin = replace(record(3, 2), title=a.title,
                   credits=(replace(record(3, 2).credits[0], name=a.credits[0].name),))
    for name, query in [
        ("verified", a),
        ("regional alias", replace(a, credits=(Artist("Sol Norte", a.primary),))),
        ("non-Latin", replace(a, credits=(Artist("星野", a.primary),))),
        ("Unicode", replace(a, credits=(Artist("SO\u0301L  1", a.primary),))),
        ("edition", replace(a, context=Context(edition="Expanded"))),
        ("missing duration", replace(a, duration_ms=None)),
        ("similar title", replace(a, title="Tides 1")),
        ("featured", replace(a, credits=a.credits + (Artist("Guest"),))),
        ("homonyms", replace(a, recording=None, credits=(Artist("Sól 1"),))),
        ("competition", replace(a, recording=None)),
    ]:
        yield name, query, catalog(twin, b, a), a.recording
    yield "conflicting ID", a, catalog(b), a.recording
    yield "wrong artist", a, catalog(twin), a.recording
    yield "absent", a, catalog(), a.recording
    yield "unavailable", a, Stopped(), a.recording
    yield "duration conflict", a, catalog(replace(a, duration_ms=200000)), a.recording
    yield "unsupported sole guess", replace(a, recording=None), catalog(b), a.recording
    for version in ("live at Pier", "remix", "rerecording"):
        other = replace(b, version=version)
        yield version, replace(other, recording=None), catalog(replace(a, version="studio"), other), b.recording


def evaluate(verbose=True):
    stats = Counter()
    elapsed = 0
    for name, query, index, truth in cases():
        batch = index.find(query)
        start = perf_counter()
        result = adjudicate(query, batch)
        elapsed += perf_counter() - start
        if result != resolve(query, index):
            raise RuntimeError("unstable decision")
        found = any(c.data.recording == truth for c in batch.rows)
        accepted = result.outcome is Outcome.ACCEPTED
        stats["targets"] += 1
        stats["available"] += batch.state is State.OK
        stats["retrieved"] += found
        stats["rank1"] += found and result.ranked[0].candidate.data.recording == truth
        stats["unique_first"] += found and result.ranked[0].candidate.data.recording == truth and all(
            r.conflicts or r.score < result.ranked[0].score for r in result.ranked[1:]
        )
        stats["accepted"] += accepted
        stats["correct"] += accepted and result.selected.recording == truth
        stats["wrong"] += accepted and result.selected.recording != truth
        stats["abstained"] += not accepted
        stats["comparisons"] += len(batch.rows)
        stats[result.outcome.name] += 1
        if verbose:
            print(name, result.outcome.value, result.reason)
    if verbose:
        print(dict(stats), "adjudication seconds", elapsed)
    return stats


def strings():
    pairs = [("D’été", ("D'ete", "D’été live")), ("星 灯", ("星灯", "星火")),
             ("Café", ("Cafe\u0301", "Cafe")), ("A & B", ("A + B", "A B Remix")),
             ("ababab", ("bababa", "abab"))]
    methods = {"difflib": lambda x, y: SequenceMatcher(None, x, y, autojunk=False).ratio()}
    try:
        from rapidfuzz.fuzz import ratio
    except ImportError:
        print("RapidFuzz unavailable")
    else:
        methods["RapidFuzz"] = lambda x, y: ratio(x, y) / 100
    for transform in (strict, loose):
        workload = [(transform(x), tuple(map(transform, options))) for x, options in pairs]
        for name, method in methods.items():
            start = perf_counter()
            for _ in range(500):
                scores = [[round(method(x, y), 3) for y in options] for x, options in workload]
            print(name, transform.__name__, scores, perf_counter() - start)


def scale(n):
    rows = [record(i, i // 4 + 2) for i in range(n)]
    index = catalog(*rows, *(replace(row, recording=Identity(Kind.RECORDING, "demo", f"alt{i}"))
                             for i, row in enumerate(rows) if i % 5 == 0))
    queries = [replace(row, recording=None) if i % 5 == 0 else row
               for i, row in enumerate(rows)]
    items = [Item("track", "available", False, row.title,
                  (Credit(row.credits[0].name, row.primary.value),), str(i),
                  row.recording.value if row.recording else None)
             for i, row in enumerate(queries)]
    snapshot = Snapshot.from_items(Revision("demo", "1"), items * 10)
    start = perf_counter()
    batches = [index.find(q) for q in queries]
    retrieval = perf_counter() - start
    start = perf_counter()
    for q, batch in zip(queries, batches):
        adjudicate(q, batch)
    comparison = perf_counter() - start
    start = perf_counter()
    report = inspect(snapshot, index, verified_namespace="demo")
    total = perf_counter() - start
    tracemalloc.start()
    inspect(snapshot, index, verified_namespace="demo")
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    ambiguous = sum(link.decision.outcome is Outcome.AMBIGUOUS for link in report.links)
    print(n + n // 5, len(report.links), report.searches, ambiguous, retrieval, comparison, total, peak)


def fixture(path):
    with closing(sqlite3.connect(path)) as db, db:
        setup(db)
        for key, (_, digest) in FILES.items():
            db.execute("INSERT INTO source VALUES(NULL,?,?,'2553414-v1','CC BY-NC-SA 4.0',?)",
                       (*key.split("-"), digest))


def history_cost():
    with TemporaryDirectory(dir="research") as folder:
        path = Path(folder) / "synthetic.sqlite"
        fixture(path)
        subject = Identity(Kind.RECORDING, "mbid", "11111111-1111-4111-8111-111111111111")
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("INSERT INTO obs VALUES(1,2,?,?,?)",
                       (subject.value, "22222222-2222-4222-8222-222222222222", '["Cloud"]'))
        reader = History(path, True)
        start = perf_counter()
        for _ in range(100):
            if reader.lookup(subject).status is not Status.FOUND:
                raise RuntimeError("fixture lookup failed")
        print("100 synthetic lookups seconds", perf_counter() - start)


def manual_probe():
    row = record()
    item = Item("track", "available", False, row.title, (Credit("Sól 1", "a1"),), "one")
    snapshot = Snapshot.from_items(Revision("probe", "1"),
                                   [replace(item, recording="r1"), item, item])
    report = inspect(snapshot, catalog(row), verified_namespace="demo", corrections=(
        Correction(snapshot.keys[1], Action.RECORDING, row.recording),))
    print("effective", Counter("unresolved" if not x.recording else
                               "manual" if x.correction else "automatic" for x in report.links))


def crowded(n=2000):
    rows = [record(i) for i in range(n)]
    index = catalog(*rows)
    start = perf_counter()
    results = Counter(resolve(q, index).outcome.value for q in rows)
    print("single artist distinct exact", n, results, perf_counter() - start)
    start = perf_counter()
    results = Counter(resolve(replace(q, recording=None), index).outcome.value for q in rows[:10])
    print("single artist broad", 10, results, perf_counter() - start)


if __name__ == "__main__":
    print(platform.python_version(), platform.processor())
    evaluate()
    strings()
    history_cost()
    manual_probe()
    crowded()
    for size in (10, 100, 1000):
        scale(size)
