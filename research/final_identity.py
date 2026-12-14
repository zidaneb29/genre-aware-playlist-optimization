"""Targeted relationship checks, no language filter on candidate eligibility."""
import json
import sys
from urllib.parse import urlencode
from research.probe import fetch

CHECKS = {
    "gaps": """SELECT DISTINCT ?artist ?item ?id ?title WHERE {
      VALUES ?artist { wd:Q4951034 wd:Q505747 wd:Q3090329 wd:Q313453 }
      ?item wdt:P175 ?artist ; wdt:P4404 ?id .
      OPTIONAL { ?item rdfs:label ?title FILTER(lang(?title)="en") }
    } LIMIT 40""",
    "guests": """SELECT ?album ?item ?guest WHERE {
      VALUES (?album ?item) { (wd:Q1091500 wd:Q139821756) (wd:Q127503 wd:Q135985654) }
      ?album p:P658 ?statement . ?statement ps:P658 ?item .
      OPTIONAL { ?statement pq:P175 ?guest }
    } LIMIT 10""",
    "versions": """SELECT DISTINCT ?item ?id ?title WHERE {
      VALUES ?artist { wd:Q26876 wd:Q1299 }
      ?item wdt:P175 ?artist ; wdt:P4404 ?id ; wdt:P1476 ?title .
      FILTER(REGEX(str(?title),"^Love Story|^Help!","i"))
    } LIMIT 20"""
}


if __name__ == "__main__" and sys.argv[1:2] == ["--live"]:
    query = CHECKS[sys.argv[2]]
    path = "/sparql?"+urlencode(dict(query=query, format="json"))
    status, _, body = fetch("query.wikidata.org",path)
    print(status)
    if status == 200:
        rows = json.loads(body)["results"]["bindings"]
        print(len(rows))
        for row in rows:
            print([v["value"].split("/")[-1][:70] for v in row.values()])
