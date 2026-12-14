"""Single selected phase of the public experiment, never an automatic workflow."""
import csv
import http.client
import json
from pathlib import Path
import sys
import time
from urllib.parse import urlencode

from research import claims, probe

ROOT = Path(__file__).parent
MB, WD = probe.TARGETS
LIMITS = {"artists": 12, "wiki": 12,
          "links": 1, "labels": 1, "songs": 5, "verify": 1, "inspect": 2}


def read(name):
    with (ROOT / name).open(encoding="utf8") as stream:
        return list(csv.DictReader(stream))


def queries(stage):
    if stage in ("labels", "songs", "verify"):
        args = dict(action="wbgetentities", format="json", languages="en")
        if stage == "songs":
            titles = read("titles.csv")
            for i in range(0, len(titles), 4):
                yield str(i), WD, "/w/api.php?" + urlencode(dict(args, sites="enwiki",
                    titles="|".join(r["enwiki"] for r in titles[i:i+4]), props="labels|claims"))
            return
        if stage == "verify":
            args.update(ids="|".join(r["qid"] for r in read("ids.csv")),
                        props="sitelinks|descriptions", sitefilter="enwiki")
        else:
            ids = "11399 37073 83270 7749 193355 546264 186472 206159 235858 1641839 56351111 83440 193207 20474 5510816 9778 170611 660984 1640319 9149801 341395 1259016 2346484 815536 20502 188450 1298934 1890098 216961 11401 211756 851213 627906 2572585 360596 817138 25094849 592330 842324"
            args.update(ids="|".join("Q"+i for i in ids.split()), props="labels")
        yield stage, WD, "/w/api.php?" + urlencode(args)
        return
    if stage == "links":
        titles = "The Beatles|Taylor Swift|Grouper (musician)|William Basinski|Burial (musician)|Aphex Twin|Nass El Ghiwane|Stromae|Radiohead|Beyoncé|Air (French band)|Lorde"
        yield "links", WD, "/w/api.php?" + urlencode(dict(action="wbgetentities", sites="enwiki", titles=titles, props="info", format="json"))
        return
    for i, row in enumerate(read("smoke.csv"), 1):
        if stage == "artists":
            yield str(i), MB, "artist?" + urlencode(dict(query='artist:"'+row["artist"]+'"', limit=5, fmt="json"))
    if stage == "artists":
        return
    for row in read("ids.csv"):
        key = row['key']
        if stage == "wiki" or (stage == "inspect" and key in ("9", "10")):
            yield key, WD, row["qid"]+".json"


def summarize(stage, data, path, notes=None):
    notes = [] if notes is None else notes
    if stage == "artists":
        return len(data["artists"])
    if stage in ("wiki", "inspect"):
        item = claims.entity(data, path.split(".")[0])
        label = claims.english(item, "labels", notes)
        claims.english(item, "descriptions", notes)
        revision = item.get("lastrevid")
        if revision is None:
            notes.append("lastrevid absent")
        else:
            claims.require(type(revision) is int and revision > 0, "lastrevid")
        return [label, revision, claims.accepted(item, "P434", notes),
                claims.accepted(item, "P136", notes)]
    entities = data["entities"]
    claims.require(isinstance(entities, dict), "entities")
    result = {}
    for q, candidate in entities.items():
        if isinstance(candidate, dict) and "missing" in candidate:
            notes.append("missing candidate")
            continue
        item = claims.entity(data, q)
        if stage == "verify":
            links = item.get("sitelinks")
            claims.require(isinstance(links, dict) and isinstance(links.get("enwiki"), dict)
                           and isinstance(links["enwiki"].get("title"), str), "sitelinks.enwiki.title")
            result[q] = claims.english(item, "descriptions", notes) is not None
        elif stage == "songs":
            result[q] = [claims.accepted(item, p, notes) for p in ("P4404", "P31")]
        elif stage == "labels":
            result[q] = claims.english(item, "labels", notes) is not None
        elif stage == "links":
            result[q] = True
        else:
            raise ValueError("unknown stage")
    return result

def run(stage, fetch=probe.fetch, sleep=time.sleep):
    jobs = list(queries(stage))
    if len(jobs) > LIMITS[stage]:
        raise ValueError("stage budget exceeded")
    failures = 0
    for key, host, path in jobs:
        sleep(2)
        url = path if path.startswith("/") else ("/ws/2/" if host == MB else "/wiki/Special:EntityData/") + path
        start = time.monotonic()
        try:
            status, retry, body = fetch(host, url)
        except (OSError, http.client.HTTPException) as exc:
            print(key, type(exc).__name__, round(time.monotonic()-start, 3))
            break
        elapsed = round(time.monotonic()-start, 3)
        result = "http"
        if status == 200:
            try:
                if len(body) > probe.LIMIT:
                    raise ValueError
                notes = []
                result = summarize(stage, json.loads(body), path, notes)
                if stage in ("wiki", "inspect"):
                    label, revision, ids, genres = result
                    result = dict(english=label is not None, revision=revision, artists=len(ids),
                                  genres=len(genres), referenced=sum(bool(g[2]) for g in genres))
                result = (result, notes)
            except (ValueError, TypeError, KeyError, AttributeError, RecursionError) as exc:
                result = ("invalid", claims.diagnostic(exc), len(body))
        print(key, status, elapsed, result, "stop" if retry is not None else "", flush=True)
        failures = failures+1 if status >= 500 else 0
        if retry is not None or status in (401, 403, 429) or failures >= 2 or (fetch is probe.fetch and failures):
            break


if __name__ == "__main__" and sys.argv[1:2] == ["--live"]:
    run(sys.argv[2])
