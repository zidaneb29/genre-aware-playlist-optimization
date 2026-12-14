"""Two fixed public controls. Explicit live invocation only."""
import http.client
import json
import sys
import time

if __package__:
    from research import claims, ledger
else:
    import claims
    import ledger

MB = "b10bbbfc-cf9e-42e0-be17-e2c3e1d2600d"
WD = "Q1299"
TARGETS = {
    "musicbrainz.org": "/ws/2/artist/" + MB + "?fmt=json",
    "www.wikidata.org": "/wiki/Special:EntityData/Q1299.json",
}
UA = "GenreAwarePlaylistResearch/0.2 (https://github.com/zidaneb29/genre-aware-playlist-optimization)"
LIMIT = ledger.LIMIT


def fetch(host, path=None):
    return ledger.attempt(host, path or TARGETS[host], _transport)


def _transport(host, path):
    client = http.client.HTTPSConnection(host, timeout=6)
    try:
        client.connect()
        client.sock.settimeout(12)
        client.request("GET", path or TARGETS[host], headers={"User-Agent": UA})
        response = client.getresponse()
        retry = response.getheader("Retry-After")
        if retry is not None:
            return response.status, retry, b""
        return response.status, retry, response.read(LIMIT + 1) if response.status == 200 else b""
    finally:
        client.close()


def validate(host, body, notes=None):
    notes = [] if notes is None else notes
    try:
        if len(body) > LIMIT:
            return "invalid"
        data = json.loads(body)
        if host == "musicbrainz.org":
            identifier, name, expected = data["id"], data["name"], MB
        else:
            item = claims.entity(data, WD)
            claims.accepted(item, "P136", notes)
            claims.accepted(item, "P434", notes)
            identifier, name, expected = item["id"], claims.english(item, "labels", notes), WD
            if name is None:
                return "identity-only"
        if not isinstance(identifier, str) or not isinstance(name, str):
            return "invalid"
        return "verified" if (identifier, name) == (expected, "The Beatles") else "conflict"
    except (ValueError, TypeError, KeyError, RecursionError) as exc:
        notes.append(claims.diagnostic(exc))
        return "invalid"


def check(host, request=fetch, sleep=time.sleep):
    rows = []
    for attempt in (1, 2):
        start = time.monotonic()
        status = retry = None
        notes = []
        try:
            status, retry, body = request(host)
            outcome = validate(host, body, notes) if status == 200 else "http"
        except RuntimeError:
            outcome = "stopped"
        except (OSError, http.client.HTTPException) as exc:
            outcome = type(exc).__name__
        rows.append(dict(host=host, attempt=attempt, status=status, outcome=outcome, notes=notes,
                         retry_after=retry is not None, seconds=round(time.monotonic()-start, 3)))
        if request is fetch or attempt == 2 or retry is not None or status not in (502, 503, 504):
            break
        sleep(5)
    return rows


if __name__ == "__main__":
    if sys.argv[1:] != ["--live"]:
        sys.exit("Requires --live and a fresh budget review")
    for provider in TARGETS:
        print(json.dumps(check(provider)), flush=True)
