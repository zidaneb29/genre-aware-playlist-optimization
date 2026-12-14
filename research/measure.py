"""Read-only aggregate measurements for the four authorized splits."""
from collections import Counter
import csv
import itertools
import json
from pathlib import Path
import sqlite3
import statistics
import sys
import time

from research.history import FILES, ID, lookup, private


COHORTS = ("wd_provisional", "independently_confirmed")


def join_targets(original, final):
    """Interpret the earlier 'verified' label only within its Wikidata scope."""
    by_key = {r["key"]: r["identity"] for r in final}
    if (len(by_key) != len(final) or len(original) != len(final)
            or set(by_key) != {r["key"] for r in original}):
        raise ValueError("crosswalk key mismatch")
    targets = []
    for row in original:
        identity = by_key[row["key"]]
        expected = "wd_provisional" if row["status"] == "verified" else row["status"]
        if identity != expected or identity not in ("wd_provisional", "plausible", "conflict", "unresolved"):
            raise ValueError("unexpected change in adjudication")
        if identity in COHORTS and not ID.fullmatch(row["candidate_mbid"]):
            raise ValueError("expected one recording identifier")
        targets.append(dict(row, identity=identity))
    return targets


def load_targets():
    def read(name):
        with Path(__file__).with_name(name).open(encoding="utf8", newline="") as stream:
            return list(csv.DictReader(stream))
    return join_targets(read("crosswalk.csv"), read("final_crosswalk.csv"))


def coverage(targets, hits, cohort):
    if cohort not in COHORTS:
        raise ValueError("unknown identity cohort")
    eligible = {r["key"] for r in targets if r["identity"] == cohort}
    return len(eligible & hits), len(eligible), len(targets)


def measure(folder):
    targets = load_targets()
    file = private(folder)/"historical.sqlite"
    db = sqlite3.connect(file.as_uri()+"?mode=ro", uri=True)
    db.execute("PRAGMA temp_store=MEMORY")
    db.execute("PRAGMA cache_size=-65536")
    if {n+"-"+s for n,s in db.execute("SELECT name,split FROM source")} != set(FILES):
        raise ValueError("incomplete splits")
    ids = [r["candidate_mbid"] for r in targets if r["identity"] == "wd_provisional"]
    for repeats in (1, 200):
        samples = []
        for rec in ids*repeats:
            start = time.perf_counter_ns()
            lookup(db, rec)
            samples.append((time.perf_counter_ns()-start)/1000)
        print("latency us",len(samples),statistics.median(samples),sorted(samples)[int(.95*len(samples)-.001)])
    print("storage", file.stat().st_size, db.execute("SELECT name,sum(pgsize) FROM dbstat GROUP BY name").fetchall())
    for name in ("lastfm","tagtraum"):
        hits = set()
        for r in targets:
            for rec in filter(None, r["candidate_mbid"].split("|")):
                labels = [json.loads(row[-1]) for row in lookup(db, rec) if row[0]==name]
                if labels:
                    hits.add(r["key"])
                    print(name,r["identity"],r["key"],rec[:8],sum(map(len,labels)),
                          sum("---" in v for group in labels for v in group))
        for cohort in COHORTS:
            matched, eligible, planned = coverage(targets,hits,cohort)
            print(name, cohort, "matched", matched, "eligible", eligible, "planned", planned,
                  "coverage", matched/eligible if eligible else "undefined", flush=True)
    counts = Counter()
    hist = {}
    for name in ("lastfm","tagtraum"):
        hist[name] = Counter()
        groups = db.execute("SELECT count(DISTINCT rg) FROM obs JOIN source ON src=id WHERE name=?", (name,)).fetchone()[0]
        print(name, "groups",groups,flush=True)
    labels = {k:Counter() for k in hist}
    depth = {k:Counter() for k in hist}
    sources = dict(db.execute("SELECT id,name FROM source"))
    rows = db.execute("SELECT rec,src,rg,labels FROM obs INDEXED BY recording ORDER BY rec")
    for rec, items in itertools.groupby(rows,lambda x:x[0]):
        seen = {}
        for _,src,rg,raw in items:
            name = sources[src]
            values = json.loads(raw)
            labels[name].update(values)
            depth[name].update(x.count("---")+1 for x in values)
            seen.setdefault(name,[]).append((rg,frozenset(values)))
        combined = {}
        for name, group in seen.items():
            counts[name]+=1
            counts[name+" duplicates"] += len(group)-len(set(group))
            counts[name+" inconsistent"] += len({x[1] for x in group})>1
            counts[name+" multi_context"] += len({x[0] for x in group})>1
            combined[name] = set.union(set(),*(x[1] for x in group))
            hist[name][len(combined[name])]+=1
        if len(seen)==2:
            counts["overlap"]+=1
            a,b = combined.values()
            counts["different"] += a != b
            counts["disjoint"] += a.isdisjoint(b)
            counts["context_diff"] += len({g for rows_ in seen.values() for g,_ in rows_})>1
    for name in labels:
        print(name, "labels",len(labels[name]), "depth",dict(depth[name]), "hist",dict(sorted(hist[name].items())),
              "top frequencies",[n for _,n in labels[name].most_common(3)])
    print(dict(counts))
    db.close()


if __name__ == "__main__":
    measure(sys.argv[1])
