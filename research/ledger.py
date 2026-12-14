"""Final phase only. A crash leaves a lock for manual review."""
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime, parsedate_to_datetime
import os
import re
import json
from pathlib import Path
import time

FILE = Path(__file__).with_name("final_requests.json")
TOTAL = 100
CAP = {"wd": 12, "mb": 0}
HOST = {"www.wikidata.org": "wd", "query.wikidata.org": "wd", "musicbrainz.org": "mb"}
LIMIT = 4_000_000


def save(file, state):
    tmp = file.with_suffix(".tmp")
    with tmp.open("x", encoding="utf8") as stream:
        json.dump(state, stream, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(tmp, file)


def cooldown(raw, observed):
    value = raw.strip()
    try:
        if re.fullmatch("[0-9]+", value):
            return (observed + timedelta(seconds=int(value))).isoformat()
        date = parsedate_to_datetime(value)
        if date.tzinfo and format_datetime(date, usegmt=True) == value:
            return date.isoformat()
    except (ValueError, TypeError, OverflowError, IndexError):
        pass
    return None


def attempt(host, path, transport, file=FILE, sleep=time.sleep):
    provider = HOST[host]
    if not file.is_file():
        raise RuntimeError("no authorized request ledger")
    lock = file.with_suffix(".lock")
    lock.touch(exist_ok=False)
    state = json.loads(file.read_text())
    rows, stops = state["attempts"], state["stops"]
    previous = [r for r in rows if r["provider"] == provider]
    if provider in stops or len(rows) >= TOTAL or len(previous) >= CAP[provider]:
        lock.unlink()
        raise RuntimeError("provider stopped or budget exhausted")
    sleep(3)
    row = dict(provider=provider, endpoint=path.split("?")[0], status=None,
               reserved=datetime.now(timezone.utc).isoformat(), outcome="reserved")
    rows.append(row)
    save(file, state)
    start = time.monotonic()
    try:
        status, retry, body = transport(host, path)
        observed = datetime.now(timezone.utc)
        row.update(status=status, retry_after=retry, bytes_read=len(body),
                   observed=observed.isoformat(), outcome="response")
        if retry is not None:
            row["retry_at"] = cooldown(retry, observed)
            stops[provider] = "Retry-After (manual clearance required)"
        elif status in (401, 403, 429) or status >= 500:
            stops[provider] = "service failure"
        elif status != 200 and previous and previous[-1]["status"] != 200:
            stops[provider] = "repeated HTTP failure"
        if len(body) > LIMIT:
            stops[provider] = "over size limit"
            raise ValueError("over size limit")
        return status, retry, body
    except BaseException as exc:
        row["outcome"] = type(exc).__name__
        stops[provider] = type(exc).__name__
        raise
    finally:
        row["seconds"] = round(time.monotonic()-start, 3)
        save(file, state)
        lock.unlink()
