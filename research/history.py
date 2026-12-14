"""Private v1 archive experiment only. No network, no raw row output."""
import bz2
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys
import time

from research.claims import UUID

FILES = {
    "tagtraum-validation": (3988371, "3ff8d4dec1d43bdc791b8a502eedba5b"),
    "tagtraum-train": (19753904, "91c1f0a325e8972dc63a02f8632b52be"),
    "lastfm-validation": (4731497, "9fc1ced2b4317993ad91fd59e718f7ef"),
    "lastfm-train": (23075281, "797a4d6dfcdbe9c405f336225a97fd9e"),
}
ID = re.compile(UUID)
MAX_LINE = 65536
MAX_BYTES = 400_000_000


def parse(line):
    if len(line) > MAX_LINE:
        return "long_line"
    try:
        fields = line.decode("utf8").rstrip("\r\n").split("\t")
    except UnicodeError:
        return "encoding"
    if len(fields) < 3 or len(fields) > 256:
        return "width"
    recording, group, *labels = fields
    if not ID.fullmatch(recording):
        return "recording"
    if not ID.fullmatch(group):
        return "group"
    while labels and not labels[-1]:
        labels.pop()
    if not labels:
        return "empty"
    if any(len(s) > 512 or not all(part.strip() for part in s.split("---")) for s in labels):
        return "label"
    return recording, group, labels


def setup(db):
    db.executescript("""
    PRAGMA temp_store=MEMORY;
    PRAGMA cache_size=-32768;
    PRAGMA max_page_count=200000;
    CREATE TABLE IF NOT EXISTS source(id INTEGER PRIMARY KEY, name TEXT, split TEXT,
        version TEXT, license TEXT, md5 TEXT, UNIQUE(name,split));
    CREATE TABLE IF NOT EXISTS obs(src INTEGER, line INTEGER, rec TEXT, rg TEXT, labels TEXT,
        PRIMARY KEY(src,line)) WITHOUT ROWID;
    CREATE INDEX IF NOT EXISTS recording ON obs(rec);
    CREATE TABLE IF NOT EXISTS invalid(src INTEGER, line INTEGER, reason TEXT);
    """)


def ingest(db, path, name, split, digest, ceiling=MAX_BYTES):
    start = time.perf_counter()
    bad = Counter()
    total = valid = duplicates = 0
    with db, bz2.open(path, "rb") as stream:
        src = db.execute("INSERT INTO source VALUES(NULL,?,?, '2553414-v1','CC BY-NC-SA 4.0',?)",
                         (name, split, digest)).lastrowid
        header = stream.readline(MAX_LINE+1)
        total += len(header)
        if total > ceiling:
            raise ValueError("expansion limit")
        if len(header) > MAX_LINE or not header.startswith(b"recordingmbid\treleasegroupmbid\tgenre"):
            raise ValueError("unexpected header")
        number = 1
        while line := stream.readline(MAX_LINE+1):
            number += 1
            total += len(line)
            if total > ceiling:
                raise ValueError("expansion limit")
            result = parse(line)
            if isinstance(result, str):
                if result == "long_line":
                    while line and not line.endswith(b"\n"):
                        line = stream.readline(MAX_LINE+1)
                        total += len(line)
                        if total > ceiling:
                            raise ValueError("expansion limit")
                bad[result] += 1
                db.execute("INSERT INTO invalid VALUES(?,?,?)", (src, number, result))
                continue
            rec, rg, labels = result
            duplicates += len(labels)-len(set(labels))
            db.execute("INSERT INTO obs VALUES(?,?,?,?,?)",
                       (src, number, rec, rg, json.dumps(labels, ensure_ascii=False)))
            valid += 1
    return dict(bytes=total, rows=number-1, valid=valid, invalid=dict(bad),
                repeated_labels=duplicates, seconds=round(time.perf_counter()-start, 3))


def lookup(db, rec):
    return db.execute("""SELECT name,split,version,license,line,rg,labels FROM obs
        JOIN source ON src=id WHERE rec=? ORDER BY src,line""", (rec,)).fetchall()


def private(folder):
    folder = Path(folder).resolve(strict=True)
    if folder.name != "metadata-research" or folder.parent.name != "genre-aware-playlist-optimization" or folder.parent.parent.name != "ChatGPT":
        raise ValueError("unexpected research folder")
    if any((p/".git").exists() for p in [folder, *folder.parents]):
        raise ValueError("Git tree")
    return folder


def main(folder, keys):
    folder = private(folder)
    db = sqlite3.connect(folder/"historical.sqlite")
    setup(db)
    for key in keys:
        size, digest = FILES[key]
        path = folder/("acousticbrainz-mediaeval-"+key+".tsv.bz2")
        with path.open("rb") as stream:
            if path.stat().st_size != size or hashlib.file_digest(stream, "md5").hexdigest() != digest:
                raise ValueError("inventory mismatch")
        result = ingest(db, path, *key.split("-"), digest)
        result["database"] = (folder/"historical.sqlite").stat().st_size
        print(key, result, flush=True)
        (folder/(key+".json")).write_text(json.dumps(result, indent=2))
    print(db.execute("PRAGMA integrity_check").fetchone()[0] == "ok")
    db.close()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
