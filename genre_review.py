"""Read-only preparation of unresolved review slots. Never assign reference labels."""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from pathlib import Path

from backend.domain import require
from backend.genre.evaluation import Reference, Split
from backend.metadata.catalog import strict


ROOT = Path(__file__).with_name("research")
DIGEST = "ae158fedb68785ac0bc940819c0aae8a0004b83c923ba1768291b30222a42508"


def prepare():
    manifest = ROOT / "expanded.csv"
    require(sha256(manifest.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == DIGEST,
            "population changed, review before use")
    names = defaultdict(set)
    counts, refs = Counter(), []
    with manifest.open(encoding="utf8", newline="") as stream:
        for i, row in enumerate(csv.DictReader(stream), 1):
            split = Split(row["split"])
            counts[row["stratum"], split] += 1
            key = f"expanded-{i:02}"
            # Matching spellings only flag review. Never merge a homonym automatically.
            names[strict(row["artist"].partition(" (")[0])].add(split)
            for suffix in ("artist", "a", "b"):
                refs.append(Reference(f"{key}-{suffix}", split, None, (key,)))
    with (ROOT / "smoke.csv").open(encoding="utf8", newline="") as stream:
        for row in csv.DictReader(stream):
            names[strict(row["artist"])].add("smoke")
    flags = tuple(sorted(name for name, splits in names.items() if len(splits) > 1))
    return tuple(refs), counts, flags


if __name__ == "__main__":
    slots, strata, flags = prepare()
    print("Unresolved slots including career targets", len(slots))
    print("Artist counts", sorted(strata.items()))
    print("Cross-split name review", flags)
