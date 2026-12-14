"""Read a closed, static AcousticBrainz v1 generation by exact historical ID."""
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
import json
from pathlib import Path
import sqlite3

from backend.domain import require
from .evidence import Annotation, Origin
from .model import Identity, Kind


MANIFEST = {
    ("tagtraum", "validation"): "3ff8d4dec1d43bdc791b8a502eedba5b",
    ("tagtraum", "train"): "91c1f0a325e8972dc63a02f8632b52be",
    ("lastfm", "validation"): "9fc1ced2b4317993ad91fd59e718f7ef",
    ("lastfm", "train"): "797a4d6dfcdbe9c405f336225a97fd9e",
}
VERSION = "2553414-v1"
LICENSE = "CC BY-NC-SA 4.0"
LIMIT = 64


class Status(StrEnum):
    FOUND = "annotations"
    EMPTY = "no annotations"
    UNSUPPORTED = "unresolved or unsupported identifier"
    DISABLED = "disabled"
    MISSING = "missing database"
    INVALID = "invalid generation"
    MALFORMED = "malformed annotation"
    ERROR = "retrieval error"
    RESTRICTED = "rights restricted"
    OVERFLOW = "too many rows"


@dataclass(frozen=True, slots=True)
class Read:
    status: Status
    annotations: tuple[Annotation, ...] = ()


def validate(db: sqlite3.Connection):
    expected = {
        "source": ("id name split version license md5", "INTEGER TEXT TEXT TEXT TEXT TEXT",
                   [1, 0, 0, 0, 0, 0]),
        "obs": ("src line rec rg labels", "INTEGER INTEGER TEXT TEXT TEXT", [1, 2, 0, 0, 0]),
    }
    for table, (names, types, pk) in expected.items():
        require(db.execute("SELECT type FROM sqlite_schema WHERE name=?", (table,)).fetchone()
                == ("table",), "missing table")
        columns = db.execute("SELECT name,type,pk FROM pragma_table_info(?) ORDER BY cid",
                             (table,)).fetchall()
        require(columns == list(zip(names.split(), types.split(), pk)), "wrong schema")
    require(db.execute("SELECT name FROM pragma_index_info('recording')").fetchall()
            == [("rec",)] and db.execute(
                "SELECT partial FROM pragma_index_list('obs') WHERE name='recording'"
            ).fetchone() == (0,), "wrong index")
    sources = {}
    for key, name, split, version, license_, digest in db.execute("SELECT * FROM source LIMIT 5"):
        require(key > 0 and version == VERSION and license_ == LICENSE
                and (name, split) in MANIFEST and MANIFEST[name, split] == digest,
                "wrong source")
        sources[key] = name, split
    require(len(sources) == len(MANIFEST) and set(sources.values()) == set(MANIFEST),
            "incomplete manifest")
    return sources


def decode(subject, rows, sources, observed):
    for src, line, rec, group, payload in rows:
        require(type(src) is int and src in sources and type(line) is int and line >= 2
                and rec == subject.value and type(payload) is str, "invalid row")
        name, split = sources[src]
        context = Identity(Kind.GROUP, "mbid", group)
        labels = json.loads(payload)
        require(type(labels) is list and 1 <= len(labels) <= 254, "invalid labels")
        for column, raw in enumerate(labels, start=3):
            origin = Origin(name, "AcousticBrainz SQLite", VERSION, LICENSE,
                            "private noncommercial research only", split, line, column,
                            observed, lineage="possible AcousticBrainz/MusicBrainz import")
            yield Annotation(subject, Kind.RECORDING, raw, origin, context)


@dataclass(frozen=True, slots=True)
class History:
    path: Path | None = None
    private_research: bool = False

    def __post_init__(self):
        require((self.path is None or isinstance(self.path, Path))
                and type(self.private_research) is bool, "invalid configuration")

    def lookup(self, subject: Identity | None, observed: datetime | None = None) -> Read:
        if self.path is None:
            return Read(Status.DISABLED)
        if self.private_research is not True:
            return Read(Status.RESTRICTED)
        if (type(subject) is not Identity or subject.kind is not Kind.RECORDING
                or subject.namespace != "mbid"):
            return Read(Status.UNSUPPORTED)
        try:
            if not self.path.is_file():
                return Read(Status.MISSING)
            uri = self.path.resolve(strict=True).as_uri() + "?mode=ro&immutable=1"
            with closing(sqlite3.connect(uri, uri=True)) as db:
                db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 524288)
                db.execute("PRAGMA trusted_schema=OFF")
                db.execute("PRAGMA query_only=ON")
                try:
                    sources = validate(db)
                except ValueError:
                    return Read(Status.INVALID)
                rows = db.execute(
                    "SELECT src,line,rec,rg,labels FROM obs INDEXED BY recording "
                    "WHERE rec=? ORDER BY src,line LIMIT ?", (subject.value, LIMIT + 1)
                ).fetchall()
                if len(rows) > LIMIT:
                    return Read(Status.OVERFLOW)
                try:
                    values = tuple(decode(subject, rows, sources, observed))
                except (ValueError, RecursionError):
                    return Read(Status.MALFORMED)
                return Read(Status.FOUND if values else Status.EMPTY, values)
        except sqlite3.DatabaseError as exc:
            if getattr(exc, "sqlite_errorcode", None) in (sqlite3.SQLITE_NOTADB, sqlite3.SQLITE_CORRUPT):
                return Read(Status.INVALID)
            return Read(Status.ERROR)
        except (OSError, UnicodeError):
            return Read(Status.ERROR)
