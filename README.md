# Genre-Aware Playlist Optimization

Propose a custom playlist order by style while keeping each primary artist together. A single distinct recording uses recording evidence even when repeated. Multiple recordings use career genres. Every occurrence stays in the playlist.

The planned editor lets you review genre sections and artist blocks together or separate recurring artists from singleton recordings. Local files stay at the end unless you opt into integration. Ordinary sorting and previous-version restoration remain with [Spotify where available](docs/NATIVE_FEATURE_AUDIT.md).

**[Phase 2A feasibility research](docs/phases/02A_FINAL.md) is complete and independently accepted.** Offline historical genre indexing and retrieval worked. General recording identity resolution remains unresolved. Live MusicBrainz access is stopped pending clarification. Phase 2B is recommended only for offline metadata engineering and requires separate authorization.

Phase 1 remains independently accepted. The Python package ingests synthetic playlists, validates occurrence permutations, plans positional moves and simulates confirmed execution and reconciliation. No production classifier, optimizer, editor or Spotify client is implemented. Spotify processing is blocked pending [policy review](docs/FEASIBILITY.md). Development and deployment must remain free beyond the existing subscription.

Start with the [Phase 1 report](docs/phases/PHASE_01.md), [product contract](docs/PRODUCT_SPEC.md), [architecture](docs/ARCHITECTURE.md) and [roadmap](docs/ROADMAP.md). The [Phase 0 probe](docs/phases/PHASE_00.md) remains a preliminary artifact.

## Offline checks

Use CPython 3.12 from the checkout root. No installation of the package, third-party runtime dependencies or credentials required. In Windows PowerShell, check for a registered 3.12 interpreter. If absent, use an existing 3.12 executable by full path or install standard CPython 3.12 with the Windows launcher. A Store alias alone can fail.

```powershell
py -0p
py -3.12 -m venv --without-pip .venv
.\.venv\Scripts\python.exe -B -m unittest -v
.\.venv\Scripts\python.exe -B benchmark.py
```

The benchmark is optional. With a working Python 3.12 on PATH, the direct offline check is

```powershell
python -B -m unittest -v
```

The legacy configuration diagnostic is outside Phase 1. Keep private configuration out of tests and benchmarks.

Project code is [MIT licensed](LICENSE). External data has [separate terms and attribution](docs/phases/02A_RIGHTS.md). Private data and live services are unnecessary for the tests.
