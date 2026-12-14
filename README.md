# Genre-Aware Playlist Optimization

Propose a custom playlist order by style while keeping each primary artist together. A single distinct recording uses recording evidence even when repeated. Multiple recordings use career genres. Every occurrence stays in the playlist.

The planned editor lets you review genre sections and artist blocks together or separate recurring artists from singleton recordings. Local files stay at the end unless you opt into integration. Ordinary sorting and previous-version restoration remain with [Spotify where available](docs/NATIVE_FEATURE_AUDIT.md).

**Phase 0 only.** This repository contains research, design and offline feasibility checks. No optimizer, editor or Spotify client is implemented. Spotify processing is blocked pending [policy review](docs/FEASIBILITY.md). The planned public demo uses synthetic examples. Development and deployment must remain free beyond the existing subscription.

Start with the [phase report](docs/phases/PHASE_00.md), [product contract](docs/PRODUCT_SPEC.md), [architecture](docs/ARCHITECTURE.md) and [roadmap](docs/ROADMAP.md).

## Offline checks

Run the tests from the repository root with Python 3.12. No packages or credentials are required.

```powershell
python -B -m unittest -v
```

For the optional local configuration check, use an existing ignored .env matching [.env.example](.env.example).

```powershell
python -B phase0_probe.py
```

Use simple KEY=value lines, optionally quoted. This checks only client ID syntax and the expected numeric loopback callback on port 8000. It cannot verify credentials, dashboard registration or account access. Never share the file or authorization details.

Project code is [MIT licensed](LICENSE). External data has separate terms.
