"""Reverse tracklist check and separately scoped recording evidence."""
import json
import sys
from urllib.parse import urlencode

from research import claims, pilot, probe


def albums(first=False):
    query = """SELECT DISTINCT ?track ?album ?label WHERE {
      VALUES ?track { wd:Q135985654 wd:Q139821756 wd:Q139822118 wd:Q138411512 wd:Q139821755 }
      ?album wdt:P658 ?track ; rdfs:label ?label .
      FILTER(LANG(?label)="en")
    } LIMIT 30"""
    if first:
        query = query.replace("wd:Q135985654 wd:Q139821756 wd:Q139822118 wd:Q138411512 wd:Q139821755",
                              "wd:Q124351652 wd:Q124411764 wd:Q66459481 wd:Q60607942")
    status, _, body = probe.fetch("query.wikidata.org", "/sparql?"+urlencode(dict(query=query, format="json")))
    print(status)
    if status == 200:
        for row in json.loads(body)["results"]["bindings"]:
            print(row["track"]["value"].split("/")[-1], row["album"]["value"].split("/")[-1],
                  row["label"]["value"][:70])


VERIFIED = {
    "Q66459481": (2564175155, "70595637-9310-45f2-a266-58f8de4874a7"),
    "Q124351652": (2564172656, "9086b742-358b-4f73-9a14-84cb1a9ce4ce"),
    "Q124411764": (2067178226, "e66b1022-d2d4-4d92-8916-72970de6426e"),
}


SECOND = {
    "Q138411512": (2465570272, "1c0377bb-c00b-4bbe-b4b2-615f13324adc"),
    "Q139821755": (2492918521, "738920d3-c6e6-41c7-b504-57761bb625fd"),
}


def evidence(group=VERIFIED):
    path = "/w/api.php?" + urlencode(dict(action="wbgetentities", format="json",
        ids="|".join(group), props="claims|info"))
    status, _, body = probe.fetch(pilot.WD, path)
    print(status)
    if status == 200:
        data = json.loads(body)
        for q, (revision, mbid) in group.items():
            item = claims.entity(data, q)
            notes = []
            ids = claims.accepted(item, "P4404", notes)
            claims.require(item.get("lastrevid") == revision and
                           [x[0] for x in ids] == [mbid], "entity.changed")
            print(q, claims.accepted(item, "P136", notes), notes)


if __name__ == "__main__" and sys.argv[1:2] == ["--live"]:
    {"albums": albums, "first": lambda: albums(True), "evidence": evidence,
     "second": lambda: evidence(SECOND)}[sys.argv[2]]()
