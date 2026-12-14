"""Inspect permitted structured facts for a fixed list of candidate items."""
import json
import sys
from urllib.parse import urlencode

from research import claims, pilot, probe

CANDIDATES = "Q124411764 Q66459481 Q60607942 Q60694342 Q124351652"


def review(ids):
    path = "/w/api.php?" + urlencode(dict(action="wbgetentities", format="json",
        languages="en", ids=ids.replace(" ", "|"), props="labels|claims|info"))
    status, retry, body = probe.fetch(pilot.WD, path)
    print(status, retry is not None)
    if status != 200:
        return
    data = json.loads(body)
    for q in ids.split():
        item = claims.entity(data, q)
        notes = []
        print(q, claims.english(item, "labels", notes), item["lastrevid"])
        for prop in ("P4404", "P31"):
            print(prop, claims.accepted(item, prop, notes))
        for prop in ("P175", "P577", "P2047", "P1433", "P1552", "P2550", "P1243", "P4404"):
            for s in item["claims"].get(prop, []):
                snak = s["mainsnak"]
                if s["rank"] == "deprecated" or snak["snaktype"] != "value":
                    continue
                value = snak["datavalue"]["value"]
                if isinstance(value, dict):
                    value = value.get("id") or value.get("time") or value.get("amount")
                dates = [v["datavalue"]["value"]["time"] for v in s.get("qualifiers", {}).get("P577", [])]
                print(prop, value, dates, [list(r["snaks"]) for r in s.get("references", [])])
        print("notes", notes)


if __name__ == "__main__" and sys.argv[1:] == ["--live"]:
    review(CANDIDATES)
