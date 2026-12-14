"""Separate synthetic correction panel and scaling probes. No private inputs."""
from dataclasses import replace
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import platform
import sys
from time import perf_counter
import tracemalloc

from backend.application.genre import evaluate, membership_index
from backend.application.metadata import inspect
from backend.domain import Revision, Snapshot
from backend.genre.classify import Fallback, Method, Policy, Support, classify
from backend.genre.evidence import Level, PairReview
from genre_eval import ARTIST, SONG, VOCAB, challenge, fact, item, proof
from metadata_eval import catalog, record


def revisions():
    print(sys.version, platform.system(), platform.release(), platform.machine())
    files = sorted([*Path("backend").rglob("*.py"), *Path().glob("test*.py"),
                    *Path("research").glob("*.py"), Path("benchmark.py"), Path("phase0_probe.py"),
                    Path("metadata_eval.py"), Path("genre_eval.py"), Path("genre_comparison.py"),
                    Path("genre_review.py")])
    manifest = sha256()
    for path in files:
        digest = sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        manifest.update(f"{digest}  {path.as_posix()}\n".encode())
    print("Python manifest", len(files), manifest.hexdigest())
    for name in ("smoke.csv", "expanded.csv", "graph.json", "final_crosswalk.csv"):
        data = (Path("research") / name).read_bytes().replace(b"\r\n", b"\n")
        print(name, sha256(data).hexdigest())


def panel():
    a, b = fact("weave"), fact("weave", "chalk")
    reviewed = (proof(a, b),)
    yield "pair", (a, b), reviewed
    for name, extra in (
        ("unknown", fact("unmapped", "reed")), ("descriptor", fact("coastal")),
        ("invalid", fact("x\x00")), ("ambiguous", fact("step")),
        ("denied", replace(fact(), permitted=False)),
        ("context", fact(level=Level.CONTEXT)),
        ("proxy", fact("Hollow", "reed", level=Level.ARTIST, subject=ARTIST)),
        ("unreviewed", fact("weave", "reed")),
    ):
        yield name, (a, b, extra), reviewed
    bridge = replace(fact("coastal"), row=replace(fact("coastal").row,
                     origin=replace(a.row.origin, lineage="chalk")))
    yield "proven", (a, b, bridge), reviewed
    for label in ("Lattice", "Hollow"):
        yield label, (a, fact(label, "chalk", level=Level.HISTORY)), ()
    rows = tuple(event(i, "Lattice" if i < 3 else "Hollow") for i in range(5))
    yield "three-v-two", rows, tuple(review(a, b) for a, b in combinations(rows, 2))


def policies():
    for method in Method:
        yield Policy.baseline(method)
        for support in (Support.ORDINAL, Support.WITNESSES):
            for fallback in Fallback:
                yield Policy(method=method, support=support, fallback=fallback)


def comparisons():
    variants = {str(i): p for i, p in enumerate(policies())}
    metrics = challenge(variants)
    print("order", *(name for name, _, _ in panel()))
    for key, policy in variants.items():
        outcomes = []
        for _, rows, reviews in panel():
            r = classify(SONG, VOCAB, rows, verified=True, reviews=reviews, policy=policy)
            prefix = "h/" if r.level is Level.HISTORY else ""
            outcomes.append(prefix + ("".join(g.key for g in r.selected) or "-"))
        data = metrics[key]
        print(policy.method.name, policy.support.name, policy.fallback.name,
              data["coverage"].numerator, data["broad"]["top"].numerator,
              data["fine"]["top"].numerator, *outcomes)


def event(i, raw="weave"):
    entry = fact(raw, event=str(i))
    return replace(entry, row=replace(entry.row, origin=replace(entry.row.origin,
                                                               lineage=f"study-{i}")))


def review(a, b):
    return PairReview(a.row, b.row, "synthetic specification", a.row.origin.lineage,
                      b.row.origin.lineage, "disjoint generated studies")


def measured(fn):
    start = perf_counter()
    result = fn()
    elapsed = perf_counter() - start
    tracemalloc.start()
    fn()
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return result, round(elapsed, 5), peak


def evidence_cost():
    print("rows mode certificates checks seconds peak_bytes")
    for n in (10, 100, 1000):
        distinct = tuple(event(i) for i in range(n))
        for mode in ("duplicate", "shared", "zero", "one", "sparse", "dense"):
            rows = distinct
            proofs = ()
            if mode == "duplicate":
                rows = (rows[0],) * n
            elif mode == "shared":
                rows = tuple(fact("weave", event=str(i)) for i in range(n))
            elif mode == "one":
                proofs = (review(*rows[:2]),)
            elif mode == "sparse":
                proofs = tuple(map(review, rows, rows[1:]))
            elif mode == "dense":
                proofs = tuple(review(a, b) for a, b in combinations(rows, 2))
            result, seconds, peak = measured(lambda: classify(
                SONG, VOCAB, rows, verified=True, reviews=proofs))
            assert bool(result.fine) == bool(proofs)
            print(n, mode, len(proofs), result.explanation.ledger.checks, seconds, peak,
                  flush=True)


def population_cost():
    print("unique artists reference_assess_s indexed_assess_s full_bridge_s peak_bytes")
    for n in (100, 500, 1000, 10000):
        records = [record(i, i + 2) for i in range(n)]
        snapshot = Snapshot.from_items(Revision("demo", "1"), [item(r) for r in records])
        report = inspect(snapshot, catalog(*records), verified_namespace="demo")
        baseline = None
        if n <= 1000:
            start = perf_counter()
            baseline = [report.assess(r.primary) for r in records]
            elapsed = round(perf_counter() - start, 5)
        start = perf_counter()
        index = membership_index(report)
        actual = [index[r.primary].assess(r.primary) for r in records]
        indexed = round(perf_counter() - start, 5)
        assert baseline is None or actual == baseline
        output, seconds, peak = measured(lambda: evaluate(report, VOCAB))
        assert tuple(o.link.key for o in output) == snapshot.keys
        assert all(x.assessment.complete and x.assessment.confirmed == 1 for x in output)
        print(n, elapsed if baseline else "skipped", indexed, seconds, peak, flush=True)


if __name__ == "__main__":
    revisions()
    comparisons()
    evidence_cost()
    population_cost()
