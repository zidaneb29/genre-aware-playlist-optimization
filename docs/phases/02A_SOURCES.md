# Source inspection and storage notes

This initial assessment predates the [completed private experiment](02A_FINAL.md). Static inspection on 2026-12-13. Links pin repository roots. Paths below are relative to those revisions. No execution or code reuse. See [rights](02A_RIGHTS.md) for licenses and decisions.

## Implementation evidence

* [Beets](https://github.com/beetbox/beets/tree/53172a1e2ba1b4d9d038b5dc47cbbc7a947af0d7), MIT. In beets/autotag/match.py, match_by_id, tag_album and tag_item try discovered or supplied identifiers and plugin candidates. Album candidates are keyed by source and identifier. assign_items handles track alignment. _sort_candidates and _recommendation apply distance, strong/medium thresholds, single-candidate and runner-up gap tests in sequence. A strong match need not pass a gap test. In distance.py, _string_dist_basic transliterates, lowercases and strips characters before normalized Levenshtein distance. track_distance compares title, conditional artist, duration with grace and maximum, medium and IDs when available. distance includes missing tracks and release context. Borrow separate diagnostics and candidate deduplication. Preserve original script, live/remix/edit tokens and conflicting IDs as vetoes. Missing duration gives less evidence. Require separation even on low distances, tune independently.
* [Picard](https://github.com/metabrainz/picard/tree/d1de24eac05d1adb5a30cd8822ec64ae3b8075ea), GPL-2.0-or-later. picard/mbjson.py recording_to_metadata stores recording identity as musicbrainz_trackid while display title can use the release track. picard/track.py _merge_folksonomy_tags combines track, album and group, optionally falling back to artists when empty, using track artists for compilations. _genres_to_metadata removes nonpositive counts, applies TagGenreFilter with minimum usage, sorts by count then name, caps, title-cases and alphabetizes for file output. An empty counter provides no selection. Preserve each evidence level here. Local tag display order cannot supply confidence. No file tagging or local integration.
* [OpenNoise](https://github.com/h0rv/opennoise/tree/d54b8ae90525b40d45470d45d36a2e5bbd7969f2), rights unresolved. Access succeeded. sources.toml includes checksums. Under src/opennoise, ingest.py filters positive listens with artist IDs and writes staged Parquet, graph.py builds TF-IDF and ALS neighbor variants, genres.py splits held-out labels, propagates seeds over transitions and explores Leiden partitions. lineage.py separately reads MB aliases and genre links and cached Wikidata queries before matching graph nodes. README describes additional style reranking and Every Noise supervision. No reproduction or upstream rights audit. Borrow source hashes and holdouts only. Listening proximity and propagated membership cannot validate ancestry.
* [MetaBrainz](https://github.com/metabrainz/genre-matching/tree/a263e6c2055e4c23d18a7aea69589f5027c3637d), no root license found. README reports nearly 6 million tags on over 1.3 million recordings during several months in 2021, from AcousticBrainz Discogs, Lastfm and Tagtraum/beaTunes. Counts and exact dates were not independently reconstructed. main.py splits triple-hyphen paths, compares normalized full names, parents, subgenres and token order, with explicit manual overrides. README describes spreadsheet review and mapping/mb_tags.csv plus three source-specific *-mapping.csv files. generate_mb_tags_for_source.py unions mapped tags per row and sorts before export. upload_tags.py batches and caches submissions under a historical rate exemption. No exemption here. Tables could seed review after a grant and current-ID checks. Neither copying mappings nor assuming compatibility between historical 4.0 and MB 3.0 is justified.
* [Soundlore](https://github.com/aydearcas/Soundlore/tree/45281c6ee20d99817034def445baf5962b174e8b), AGPL-3.0 code, separate DATA-LICENSE.md. build/filter_artists.py slim sorts genre votes. sources/musicbrainz/artist_genres_extract.meta.json dates the dump to 2026-10-10 and reports 214,970 artists with genres plus 48,338 listed without. build/profiles.py resolves text profiles. build/build_genres.py maps subgenre, influence and fusion in both directions and uses profile availability and size in confidence. build/build_artists.py thresholds votes, allows P136 fallback, and mixes resource and vote cosine similarity. README reports a 60/40 artist blend, editorial selection among neighbors, and AI-assisted draft definitions and profiles still needing expert review. Confidence and nearest neighbors lack independent validation. Push-triggered site builds provide no guaranteed source refresh cadence.

### Soundlore inventory

Observed Git tree blob lengths in bytes, no bulk file retrieval. Plain files are stored sizes before any HTTP compression. Gzip expansion unknown. For planning only a 3–8× multiplier on the 27.23 MB gzip pair implies 82–218 MB expanded. Verify against a cleared stream before allocation.

|Path|Bytes|Role|
|---|---:|---|
|sources/musicbrainz_genres.json|924678|vocabulary and linked edges|
|sources/musicbrainz/artist_genres_extract.jsonl.gz|21284057|mixed artist extract|
|sources/wikidata/artists_wikidata.tsv.gz|5945846|WD extract|
|genres/profiles_*.txt|140551|14 original profile files combined|
|concepts/definitions_en.tsv|150820|definition layer|
|viewer/concepts.json|763701|thesaurus|
|viewer/genres.json|2095379|compiled genres|
|viewer/artists.json|15348287|artist rows|
|viewer/artist_neighbors.json|10700160|derived neighbor indices and scores|

## Historical annotations

[Zenodo v1](https://zenodo.org/records/2553414), published 2018-10-29. Exact bytes from [record metadata](https://zenodo.org/api/records/2553414), pattern acousticbrainz-mediaeval-{source}-{split}.tsv.bz2. Exclude ten feature archives, hidden tests and AllMusic. No archive downloaded or checksum validated.

|Source|train|validation|Original level|
|---|---:|---:|---|
|discogs|37415385|7753086|album assigned to tracks|
|lastfm|23075281|4731497|track folksonomy|
|tagtraum|19753904|3988371|track tags|
|Total|80244570|16472954|96,717,524 bytes or 96.718 decimal MB|

[MTG schema and examples](https://github.com/MTG/acousticbrainz-genre-dataset/blob/1822e4222dedcf23b85c8f6c51d8f15c12235954/data/README.md) show recording MBID, one contextual release-group MBID and variable alphabetical labels, including parent---child strings. Split tabs before parsing paths. Never rank by column. A historical ID may redirect and that group need not exhaust memberships. See Bogdanov, Porter, Schreiber, Urbano and Oramas, [The AcousticBrainz Genre Dataset, ISMIR 2019](https://archives.ismir.net/ismir2019/paper/000042.pdf), §3 and Table 2 for source levels and full populations. Cite this work and credit the [dataset](https://mtg.github.io/acousticbrainz-genre-dataset/) if used. Recording matches were historical, recent releases cannot be presumed covered. Neither current incremental recall nor overlap per vote is established.

## SQLite feasibility proposal

Use one read-only generation per compatible rights domain. Proposed relations, with composite uniqueness on every bridge and lookup indexes in both directions where needed.

* source(version, channel, upstream, checksum, license, retrieved_at), entity(kind, namespace, id, verified_at), redirect(kind, old, canonical, observed_at). Retain original IDs, reject cycles, quarantine splits and broken links.
* credit(recording, position, artist, credited_as), track(release, position, recording), member(release, group), historical_context(recording, group, source). Keep groups many-to-many through releases.
* observation(source, row_key, subject, original_level, raw_label, observed_at, lineage), genre(id, revision), mapping(source, raw_label, rule_revision, genre, decision), edge(from_id, type, to_id, revision, source). Multiple candidates allowed, unknown and rejected mappings explicit. Separate ingest time from unknown annotation time.
* Stream bz2 and TSV with bounded rows, validate IDs, insert in transactions, build indexes after load. Linear parse plus roughly O(n log n) indexing. Verify hashes and counts, rebuild and switch generations atomically after validation. Never silently promote redirected observations. Fetch by subject and level, join source and mappings, return lineage and terms. Collapse duplicates by canonical subject, original source event, level and genre while keeping every retrieval path. Treat unresolved shared lineage as dependent.
* Planning estimate only. Around two million rows at 100–180 bytes imply 200–360 MB TSV. At three labels per row and 24–48 bytes per integer-key index entry, two indexes alone could use 288–576 MB. Budget extra for tables, staging and rebuilds. Measure pages and query plans on approved small samples first. No SQLite import or performance benchmark performed. No evidence yet for a columnar stack.
