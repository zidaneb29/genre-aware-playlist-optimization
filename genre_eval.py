"""Authored challenges and single-run synthetic costs. No external data access."""
import json
from pathlib import Path
from time import perf_counter
import tracemalloc

from backend.application.genre import Evidence, evaluate
from backend.application.metadata import inspect
from backend.domain import Credit as Performer, Item, Revision, Snapshot
from backend.genre.classify import Method, Policy, classify
from backend.genre.evaluation import Reference, Split, compare
from backend.genre.evidence import Attribution, Level, PairReview
from backend.genre.mapping import Alias, Vocabulary
from backend.genre.taxonomy import Concept, Credit, Edge, EdgeType, Genre, Taxonomy, Term
from backend.metadata.evidence import Annotation, Origin
from metadata_eval import catalog, record


ARTIST = record().primary
SONG = record().recording
SOURCE = Credit("authored", "synthetic-1", "MIT", "fixture specification")


def vocabulary():
    data = json.loads(Path(__file__).with_name("research").joinpath("graph.json").read_text("utf8"))
    version = data["version"]
    nodes = tuple(Concept(Genre(k), Term(v), SOURCE) for k, v in data["nodes"].items())
    edges = tuple(Edge(Genre(a), Genre(b), kind, SOURCE)
                  for kind in EdgeType for a, b in data[kind.value])
    names = {v: [k] for k, v in data["nodes"].items()}
    names.update(data["aliases"])
    names["Lattice---Woven pulse"] = ["c"]
    aliases = [Alias(provider, "1", Term(name), version, tuple(map(Genre, keys)), SOURCE)
               for provider in ("ink", "chalk", "reed") for name, keys in names.items()]
    aliases.extend(Alias("ink", "1", Term(name), version, (), SOURCE, descriptor)
                   for name, descriptor in data["exclude"].items())
    aliases.append(Alias("chalk", "1", Term("step"), version, (Genre("f"),), SOURCE,
                         override=True))
    return Vocabulary("rules-1", Taxonomy(version, nodes, edges), tuple(aliases))


def fact(raw="Lattice", source="ink", target=SONG, level=Level.DIRECT, subject=None,
         group=None, period=None, event="one"):
    subject = subject or target
    origin = Origin(source, "authored", "1", "MIT", "synthetic only", event=event,
                    lineage=source, verified_lineage=True)
    return Attribution(target, Annotation(subject, subject.kind, raw, origin, group),
                       level, "fixture relationship", True, period=period,
                       applicable=subject != target)


def proof(a, b):
    return PairReview(a.row, b.row, "synthetic contract", a.row.origin.source,
                      b.row.origin.source, "fixture defines disjoint generated events")


def item(row):
    return Item("track", "available", False, row.title,
                (Performer(row.credits[0].name, row.primary.value),),
                row.recording.value, row.recording.value)


def challenge(policies=None):
    cases = [
        (("Lattice",), "a", ""),
        (("weave",), "ab", "c"),
        (("weave", "Woven pulse"), "ab", "c"),
        (("Lattice", "Hollow"), "ae", ""),
        (("step",), "e", "f"),
        (("coastal",), "a", ""),
        (("glass swing",), "e", ""),
        ((), "b", ""),
        (("Lattice", "Lattice", "Amber weave"), "a", ""),
        (("Lattice", "Lattice", "Hollow"), "a", ""),
    ]
    policies = policies or {m.value: Policy.baseline(m) for m in Method}
    refs, systems = [], {name: {} for name in policies}
    for i, (terms, broad, fine) in enumerate(cases):
        subject = record(i).recording
        key = str(i)
        refs.append(Reference(key, Split.SYNTHETIC, subject, (key,), tuple(map(Genre, broad)),
                              tuple(map(Genre, fine)), citations=("challenge specification",),
                              families=("fixture intent",), identity_review="constructed",
                              adjudication="authored expectation", taxonomy=VOCAB.graph.version))
        rows = tuple(fact(t, s, subject) for t, s in zip(terms, ("ink", "chalk", "reed")))
        reviews = tuple(proof(a, b) for j, a in enumerate(rows) for b in rows[j+1:])
        for name, policy in policies.items():
            systems[name][key] = classify(subject, VOCAB, rows, verified=True,
                                          reviews=reviews, policy=policy)
    return compare(tuple(refs), Split.SYNTHETIC, systems, VOCAB.graph,
                   tested_families=("synthetic inputs",))


def timed(name, function):
    start = perf_counter()
    result = function()
    print(name, round(perf_counter() - start, 5), "s")
    return result


def build(n):
    nodes = tuple(Concept(Genre(str(i)), Term(f"style {i}"), SOURCE) for i in range(n))
    edges = tuple(Edge(nodes[i].genre, nodes[j].genre, EdgeType.PARENT, SOURCE)
                  for i in range(1, n) for j in sorted({i // 2, i // 3}))
    return Taxonomy("bench", nodes, edges)


def benchmark():
    for n in (32, 4096):
        graph = timed(f"graph {n}", lambda: build(n))
        timed("1000 ancestor queries", lambda: sum(len(graph.ancestors(Genre(str(n-1))))
                                                    for _ in range(1000)))
    rows = timed("10000 annotations", lambda: tuple(fact(event=str(i // 10)) for i in range(10000)))
    result = timed("map and classify shared events",
                   lambda: classify(SONG, VOCAB, rows, verified=True))
    assert len(result.explanation.observations) == 10000 and len(result.explanation.support) == 1
    for career in (False, True):
        target = ARTIST if career else SONG
        level = Level.CAREER if career else Level.DIRECT
        packet = Evidence(target, (fact(target=target, level=level),))
        timed(f"1000 {level.value}", lambda: sum(bool(classify(target, VOCAB, packet.rows,
                                                              verified=True).selected)
                                                for _ in range(1000)))
    records = [record(i, i // 2 + 2) for i in range(100)]
    packets = tuple(Evidence(r.primary, (fact(target=r.primary, level=Level.CAREER),))
                    for r in records[::2])
    index = catalog(*records)
    for copies in (1, 10, 100):
        snapshot = Snapshot.from_items(Revision("demo", "1"), [item(r) for r in records] * copies)
        report = timed(f"{100 * copies} identity", lambda: inspect(snapshot, index,
                                                                  verified_namespace="demo"))
        output = timed("genre bridge", lambda: evaluate(report, VOCAB, packets))
        assert tuple(x.link.key for x in output) == snapshot.keys
        assert len({id(x.genre) for x in output}) == 50
        tracemalloc.start()
        evaluate(report, VOCAB, packets)
        print("bridge peak bytes", tracemalloc.get_traced_memory()[1])
        tracemalloc.stop()


VOCAB = vocabulary()

if __name__ == "__main__":
    for name, data in challenge().items():
        print("synthetic", name, {k: data[k] for k in ("coverage", "fallback", "stability")})
        for depth in ("broad", "fine"):
            print(depth, data[depth])
        print("mapping", data["mapping"], "disagreement", data["disagreement"])
    benchmark()
