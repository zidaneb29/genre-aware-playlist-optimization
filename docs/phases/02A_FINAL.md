# Phase 2A · accepted feasibility milestone

Independent review accepted Phase 2A. The reviewer reconstructed the project and reproduced all 74 pre-publication tests on Linux CPython 3.13 in 0.556 seconds. The reviewer also confirmed the final identity outcomes, annotation counts, five-request ledger and SHA-256 of the earlier closed ledger. The [initial study](PHASE_02A.md) and [follow-up](02A_FOLLOWUP.md) record earlier decisions.

## What the experiment established

Streaming import and exact recording-ID lookup in a local SQLite index worked for historical annotations. Historical evidence can supplement sparse artist and track statements. Finding an identifier in an archive does not confirm that it describes the intended performance.

The [frozen targets](../../research/smoke.csv) produced five provisional Wikidata matches, two plausible candidates, one conflict and sixteen unresolved targets. None was independently confirmed. These cases cannot estimate global coverage. The original [identity crosswalk](../../research/crosswalk.csv) used verified within Wikidata only. The [publication crosswalk](../../research/final_crosswalk.csv) makes that scope explicit. [Measurement code](../../research/measure.py) joins by target key, rejects unexpected adjudication changes and reports separate denominators. An empty cohort has undefined coverage. The [importer](../../research/history.py) now checks the decompression budget starting with the header. These publication corrections used offline tests only.

The final five Wikidata requests returned HTTP 200. Performer and tracklist relationships did not resolve the remaining regional, niche, guest or version challenges. MusicBrainz remains stopped because an earlier 503 response had a Retry-After value whose duration was not retained. No clearance for search, browse or lookup was established. The proposed question for MetaBrainz is whether a documented maximum cooldown applies when that header is lost, and whether it covers all three operations. No live diagnostic is authorized by this checkpoint. Request logs remain private.

## Data and attribution

The [AcousticBrainz Genre Dataset](https://mtg.github.io/acousticbrainz-genre-dataset/) historical Lastfm and Tagtraum annotations were studied privately under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Credit Bogdanov, Porter, Schreiber, Urbano and Oramas, [The AcousticBrainz Genre Dataset, ISMIR 2019](https://archives.ismir.net/ismir2019/paper/000042.pdf). The study used the [Zenodo v1 release](https://zenodo.org/records/2553414). The live Last.fm service was excluded. Historical [MusicBrainz imports](https://github.com/metabrainz/genre-matching) may share the same underlying evidence.

The full report, detailed measurements, archives, derived database and annotation-level results remain outside the public checkpoint. Public manifests contain authored selections and independent structured facts from [Wikidata](https://www.wikidata.org/wiki/Wikidata:Data_access) and [MusicBrainz core](https://musicbrainz.org/doc/About/Data_License). See the [field-level rights ledger](02A_RIGHTS.md). The [MIT license](../../LICENSE) covers project code. It grants no additional rights to third-party content.

## Next decision

Phase 2B is recommended only for offline metadata engineering and requires separate authorization. Preserve provenance, ambiguity and explicit missing-evidence states. General recording identity resolution is unresolved. Retain regional, niche, guest and alternate-version challenges in [independent evaluation](02A_EVALUATION.md). Spotify integration stays [blocked](../FEASIBILITY.md). No production classifier or optimizer has been implemented.
