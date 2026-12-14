"""Bounded WDQS candidate discovery only. No label or genre inference."""
import json
import re
import sys
from urllib.parse import urlencode

from research import claims, pilot, probe


def lookup(works=False):
    artists = {row["qid"] for row in pilot.read("ids.csv")}
    if len(artists) != 12 or not all(re.fullmatch(claims.QID, q) for q in artists):
        raise ValueError("artist manifest")
    values = " ".join("wd:"+q for q in sorted(artists))
    query = """
    SELECT DISTINCT ?artist ?item ?mbid ?title WHERE {
      VALUES ?artist { """ + values + """ }
      ?item wdt:P175 ?artist ; wdt:P4404 ?mbid ; rdfs:label ?title .
      FILTER(LANG(?title)="en")
      FILTER(REGEX(STR(?title), "help!|love story|heavy water|alien observer|dlp 1|archangel|moth|windowlicker|ya sah|mahmouma|alors on danse|creep|idioteque|crazy in love|texas hold|sexy boy|all i need|royals|what was that", "i"))
    } LIMIT 40"""
    if works:
        query = """SELECT DISTINCT ?artist ?item ?mbid WHERE {
          VALUES ?work { wd:Q839842 wd:Q1764379 wd:Q6917207 wd:Q1970645 wd:Q708698
            wd:Q863433 wd:Q2378884 wd:Q148511 wd:Q124507936 wd:Q7458881 wd:Q4728851 wd:Q134007020 }
          VALUES ?artist { """ + values + """ }
          ?item wdt:P2550 ?work ; wdt:P4404 ?mbid ; wdt:P175 ?artist .
        } LIMIT 40"""
    path = "/sparql?" + urlencode(dict(query=query, format="json"))
    status, retry, body = probe.fetch("query.wikidata.org", path)
    print(status, "retry header", retry is not None)
    if status != 200:
        return
    rows = json.loads(body)["results"]["bindings"]
    claims.require(isinstance(rows, list) and len(rows) <= 40, "bindings")
    output = []
    for row in rows:
        artist, item, mbid = (row[k]["value"] for k in ("artist", "item", "mbid"))
        claims.require(artist.rsplit("/", 1)[-1] in artists and
                       re.fullmatch(r"https?://www.wikidata.org/entity/"+claims.QID, item)
                       and re.fullmatch(claims.UUID, mbid), "binding.id")
        output.append((artist.rsplit("/", 1)[-1], item.rsplit("/", 1)[-1], mbid))
    print("candidate count", len(output), output)


if __name__ == "__main__" and sys.argv[1:] in (["--live"], ["--live", "works"]):
    lookup(len(sys.argv) == 3)
