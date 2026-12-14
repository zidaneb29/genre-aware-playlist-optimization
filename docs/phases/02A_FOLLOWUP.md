# Targeted Phase 2A follow-up

**Historical decision, superseded by the [accepted checkpoint](02A_FINAL.md).** Five album tracks were identifiable in Wikidata, across five strata. Neither the regional stratum nor a matched alternate-version pair passed. Cross-provider confirmation and MusicBrainz availability remain unresolved. No production changes. The original smoke CSV and expanded population are unchanged.

## Scope and validation

Independent review on Linux CPython 3.13.5 passed 52 tests in 0.514 s and reproduced the original artist counts including 46 statements, 22 with references. Rights, source review, evaluation design and proposed architecture were accepted in principle. Review reproduced a null genre for a novalue snak.

Two fresh Special:EntityData responses returned HTTP 200. Both lacked **labels.en**. The old required English label access explains a reproducible KeyError. Byte lengths match the original rechecks. Without original payloads or revision IDs, identical content cannot be proven. This was a parser assumption. The already reviewed artist sitelinks and expected QIDs establish identity here.

|Artist|Revision|Bytes|Active P434|Concrete P136|With references|
|---|---:|---:|---:|---:|---:|
|Radiohead Q44190|2576068243|136256|2|8|5|
|Beyoncé Q36153|2582170359|370888|1|3|0|

Do not collapse Radiohead's two artist IDs. Combining the ten original rows and two rechecks yields 57 statements with 27 referenced across different observations. A reference count does not validate a claim. No revised specificity score for these artists.

[Validator](../../research/claims.py) checks expected identity, type, claim container, statement rank, snak property and kind, typed values, identifiers and reference containers on selected properties. Missing label, description or revision stays absent. Missing property or [] in a valid claims object yields zero. Invalid values fail the observation. Deprecated, somevalue and novalue are reported separately and excluded. Diagnostics retain field paths. No original response body stored. Manual review helpers extract selected public structured facts only.

## Access and accounting

The private ledger records 15/80 additional attempts, all 200 without Retry-After, no retries. Wikidata 15/24 including query service, MusicBrainz 0/0, all other music providers 0/0. Original 25 plus 15 gives 40 overall. Documentation and license reads excluded. Ledger seconds measure transport, excluding 3 s mandatory waits and pilot stage delays. Both providers are now closed.

[Ledger code](../../research/ledger.py) reserves before transport, counts unsuccessful calls, locks across processes in this checkout and stops on overload, access denial, Retry-After of any form, repeated HTTP failure, timeout or oversize. One request at a time, no redirects or automatic live retries. Connect 6 s, response socket 12 s per operation, accepted body ≤4,000,000 bytes. A stale lock requires review. Keep one ledger for all stages, never reset by switching checkouts. The ceiling depends on preserving this file. Tests use isolated synthetic ledgers.

Verified [Wikimedia policy](https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits), [WDQS limits](https://www.mediawiki.org/wiki/Wikidata_Query_Service/User_Manual/en) and [MB rules](https://musicbrainz.org/doc/MusicBrainz_API/Rate_Limiting). Project URL user-agent retained. The previous MB Retry-After value was never saved. Elapsed cooldown cannot be proven. No MB endpoint, mirror or proxy was used for music retrieval. The [November 30 report](https://community.metabrainz.org/t/musicbrainz-ws-search-endpoints-intermittently-timing-out-today-2026-11-30/816150) describes intermittent search failures while lookups worked. It cannot establish our cause.

|MusicBrainz operation|Original observation|Follow-up|
|---|---|---|
|Artist lookup|200, Beatles ID/name confirmed|Stopped|
|Recording lookup|Unmeasured|Stopped|
|Artist search|503 with Retry-After|Stopped|
|Recording search|Unmeasured|Stopped|
|Browse linked recordings or releases|Unmeasured|Stopped|

[Lookup](https://musicbrainz.org/doc/MusicBrainz_API) needs an ID. Browse enumerates related entities from an anchor. [Recording search](https://musicbrainz.org/doc/MusicBrainz_API/Search/RecordingSearch) can generate candidates by artist ID, title and duration. Each needs separate testing after clearance. An available lookup alone cannot resolve arbitrary titles or establish scale.

## Identity adjudication

[Crosswalk](../../research/crosswalk.csv) keys join the one-based [frozen row](../../research/smoke.csv) and a/b slot. Credit order is intended, including guest challenges. Context QIDs are supporting leads, sometimes only song pages. Blank means unavailable. Pipe-separated candidates align positionally. No authoritative target error established. Keep Four Tet first as written for 5b until credit review. Treat 9a as the Pablo Honey recording only, with 1992 single equivalence pending.

A work is the composition ([P435](https://www.wikidata.org/wiki/Property:P435)). A [recording](https://musicbrainz.org/doc/Recording) captures distinct audio ([P4404](https://www.wikidata.org/wiki/Property:P4404)). A track is a position on a release, a release is an edition, and a release group clusters editions. A different edition or remaster can reuse the recording. A live performance, remix or rerecording needs version-specific evidence. Never resolve by shared title or ISRC alone.

Manual acceptance required a unique active recording ID, matching performer, recording item, compatible title or [P2550](https://www.wikidata.org/wiki/Property:P2550) link to the intended song, and an explicit reverse [album tracklist](https://www.wikidata.org/wiki/Property:P658) with matching artist and date. Checked studio flag where specified. Ambiguous guest credits held back. Verified means accepted at album-track scope within WD. MB canonical IDs, redirects, mastering details and independent sources remain unchecked. The genre stage rechecked revision and MBID before counting.

|Key and item|Version evidence|Direct P136 on track|
|---|---|---|
|2a [Love Story](https://www.wikidata.org/wiki/Q124351652)|Studio, 237 s, Fearless 2008 and original single|Country pop, 1|
|5a [Archangel](https://www.wikidata.org/wiki/Q124411764)|Studio, Untrue 2007|Valid empty|
|9a [Creep](https://www.wikidata.org/wiki/Q66459481)|Studio, Pablo Honey 1993, also compilation|Alternative rock and grunge, 2|
|9b [Idioteque](https://www.wikidata.org/wiki/Q138411512)|Kid A 2000, 309 s, song Q2378884|Valid empty|
|11a [Sexy Boy](https://www.wikidata.org/wiki/Q139821755)|Moon Safari 1998, 298 s, song Q7458881|Valid empty|

Five verified (20.8%), two plausible, one conflicting and 16 unresolved. Help! has multiple candidate recordings. A title substring also found Mother Nature's Son, rejected. Neither candidate discovery method is exhaustive, particularly for transliterations and missing English labels.

**Direct coverage 2/5 (40%). Observed yield 2/24 (8.3%).** Both positives have style-specific labels, zero broad-only, 3/5 valid empty. Each of three statements has one reference, origin unadjudicated. Recording-item attachment does not guarantee direct listening evidence. Album inheritance and historical imports cannot be ruled out. Zero transport, validation or rights failures among the five reads in two batches. Other 19 unverified. No MB genre denominator. No fallback applied. Linked albums in the crosswalk are candidates before explicitly marked artist fallback. No independent disagreement or accuracy estimate.

## Reproduction record

In ledger order, using bundled Python with -B from checkout root. Live stages require renewed authorization. Files evolved during the experiment. The following identifies corresponding final helpers and batch parameters.

1. Attempts 1–2, -m research.pilot --live inspect.
2. Attempt 3, -m research.recordings --live, 12 artist IDs and title filter, six rows. Attempt 4, -m research.review --live.
3. Attempts 5–6, research.review.review with Q66459481 Q124351652 Q124411764 Q60607942 Q221241 Q959272 Q55850593 Q208994 then Q15975575 (studio recording).
4. Attempt 7, -m research.context --live first. Attempt 8, review Q842214 Q2445090 Q124351659 Q201816. Attempt 9, context stage evidence. Attempt 10, wbgetentities labels in English for Q11366 Q11365 Q2280497.
5. Attempt 11, -m research.recordings --live works, 12 prior song/page candidates and frozen performers, eight rows, five new items. Attempt 12, review Q135985654 Q139821756 Q139822118 Q138411512 Q139821755.
6. Attempt 13, context stage albums. Attempt 14, review Q1091500 Q127503 Q220726 Q7458881 Q4728851 Q148511 Q2378884. Attempt 15, context stage second. Queries bounded at 40 candidate or 30 tracklist rows.

Windows 11, CPython 3.12.16, python -B -m unittest -v passed all 65 tests including 13 new offline regressions. An initial sandbox temp-directory failure was fixed by using isolated test directories inside the checkout. No changes to Phase 0 or 1.

## Historical decision for separate authorization

Prioritize **Tagtraum first, then Lastfm**, both track-oriented. [Zenodo inventory](https://zenodo.org/records/2553414), prefix acousticbrainz-mediaeval- and suffix .tsv.bz2. Exact compressed bytes from the original inventory.

|Stem|Bytes|
|---|---:|
|tagtraum-validation|3,988,371|
|tagtraum-train|19,753,904|
|lastfm-validation|4,731,497|
|lastfm-train|23,075,281|
|Combined|51,549,053|

Start with the smaller validation archive to test parsing and rights isolation. Validation-only misses cannot establish full absence. After approval stream both splits per source, verify published checksums, retain historical IDs and separately verified redirects, count exact and redirected matches separately. Estimate 100–200 MB expanded TSV at 2–4× compressed, roughly 150–300 MB for two indexes at one million rows × three tags × 24–48 bytes per entry. Allow 1–2 GB free including tables and staging. Planning estimates only.

[MTG terms](https://mtg.github.io/acousticbrainz-genre-dataset/) and [CC BY-NC-SA 4.0 §§2–4](https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode.en) support private noncommercial study subject to rights held by licensors. Retain credits, source, license, notices and changes. Cite Bogdanov, Porter, Schreiber, Urbano and Oramas, [ISMIR 2019](https://archives.ismir.net/ismir2019/paper/000042.pdf). Keep indexes outside Git under Documents/ChatGPT. A new protected database incorporating substantial contents may be adapted material under §4. Sharing adaptations triggers share-alike. Keep MIT code independently distributed. Do not ship rows, indexes or reconstructed mappings. Prefer non-reconstructive aggregate counts with credit after review and publication authorization. Upstream rights and database jurisdiction still need independent review.

Historical Lastfm tags and beaTunes-derived Tagtraum labels predate recent targets. No live Last.fm. Defer album-derived Discogs, exclude AllMusic. [Historical MB imports](https://github.com/metabrainz/genre-matching) preclude treating agreement as independent. Measure incremental retrieval only. No archive downloaded.

Review crosswalk versions and guest omissions, WD reference provenance, parser cases, ledger stops and historical rights before any further experiment. Require a verified regional example and contrasting version pair before reconsidering 2B.
