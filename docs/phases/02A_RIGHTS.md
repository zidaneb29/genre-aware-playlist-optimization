# Phase 2A rights ledger · reviewed 2026-12-13

[Final experiment](02A_FINAL.md) authorized private noncommercial Lastfm and Tagtraum indexing for this study. The earlier documentation-only decisions below remain applicable to other uses. No distribution approved.

Read both tables together. Each field row inherits the full policy keyed below, plus its channel conditions. This is a conservative project decision pending independent review. No third-party software or datasets vendored. Only structured Wikidata observations and one verified MusicBrainz core ID accompany authored examples. No license for linked articles, lyrics, images or audio is inferred.

|Key and terms|Attribution|Commercial|Share alike|Local copies|Redistribution|Refresh / deletion|
|---|---|---|---|---|---|---|
|0 [CC0](https://creativecommons.org/publicdomain/zero/1.0/)|Optional, retain source, ID and revision|Yes for facts|No|Yes|Yes|No fixed expiry identified, recheck merges|
|3 [BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/)|Creator, source, title if given, license, changes|No|Adaptations under same terms by project policy|Private NC after approval|Conditional under terms, blocked here|No fixed expiry identified, invalidate on source change|
|4 [BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)|Creators, source, notices, license, changes and dataset citation|No|Same terms for shared adaptations|Private NC after approval|Conditional, blocked here|As 3, track withdrawals|
|B [BY 4.0](https://creativecommons.org/licenses/by/4.0/)|Creator, source, notices, license and changes|Yes|No|Yes|With credit|No fixed expiry identified|
|M [MIT](../../LICENSE)|Copyright and permission notice on substantial copies|Yes|No|Yes|With notice|No fixed expiry|
|G GPL / AGPL per row|Retain notices and license|Yes|Covered derivatives, source obligations including AGPL network provision where applicable|Study only here|No project reuse approved|Review corresponding source obligations on each change|
|U unclear, restricted or excluded|Unresolved unless specified|No clearance|Unresolved|No|No|Do not retain|
|D [Discogs terms](https://support.discogs.com/hc/en-us/articles/360009334593-API-Terms-of-Use)|Prominent prescribed disclaimer and adjacent linked Discogs credit with ranking credit|API use conditional|No assumption for unlisted fields|Necessary service period only|No project export|Remove when unnecessary, never display over six hours behind source, review termination|

## Field decisions

Channel codes include applicable access constraints. MB means [noncommercial web service](https://musicbrainz.org/doc/MusicBrainz_API) with [identifying agent and 1/s average per IP](https://musicbrainz.org/doc/MusicBrainz_API/Rate_Limiting), here 2 s gaps, stop on Retry-After. WD means [structured entity reads](https://www.wikidata.org/wiki/Wikidata:Data_access) with [identified bot limits](https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits), serial and stop on 429. File means repository or archive documentation only with no music API or bulk retrieval authorization. Code means public source inspection only. Private inputs, if later cleared, belong outside Git under Documents/ChatGPT, with separate stores per terms. Do not combine 3 and 4 into one distributable database without review.

|Provider / endpoint or asset and official basis|Entity and fields|Underlying source → channel|Key|Permitted use here and unresolved issues|
|---|---|---|---|---|
|MusicBrainz [core](https://musicbrainz.org/doc/About/Data_License)|artist, recording, track, release, group, work IDs, credits, aliases, dates, ISRC|editors → MB /ws/2|0|Identity facts only, exclude annotations and search indexes, validate redirects|
|MusicBrainz [genre vocabulary and links](https://musicbrainz.org/doc/MusicBrainz_Database/Download)|genre MBID, name, aliases, typed edges|editorial core → MB genre / dump|0 provisional|Candidate graph only, confirm precise table membership before import|
|MusicBrainz [derived](https://musicbrainz.org/doc/MusicBrainz_Database/Download)|artist, recording, release and group genres, tag counts|votes including imports → MB inc=genres|3|NC aggregate feasibility only, no persistent API associations, per-vote origin unclear|
|Wikidata [entity JSON](https://www.wikidata.org/wiki/Wikidata:Data_access)|artist QID, revision, P434, rank, reference count, sitelink target|community → WD|0|Identity check, one-to-many aliases unresolved|
|Wikidata [claims](https://www.wikidata.org/wiki/Wikidata:Data_access)|song, work, recording P31/P435/P4404, genre P136, P279 and rank|community and imported references → WD|0|Aggregate and fact checks, no copied reference works, P279 mapping unreviewed|
|Soundlore [source JSON](https://github.com/aydearcas/Soundlore/blob/45281c6ee20d99817034def445baf5962b174e8b/DATA-LICENSE.md)|genre IDs, names, subgenre, influence, fusion, artist names and QIDs|MB core and WD → File|0 claimed|Compare original sources first, check upstream field scope|
|Soundlore [artist extract and viewer](https://github.com/aydearcas/Soundlore/blob/45281c6ee20d99817034def445baf5962b174e8b/DATA-LICENSE.md)|votes, artist genres, neighbors and scores|MB votes plus WD fallback and inferred similarities → File|3|No reuse, mixed lineage, credit MusicBrainz and Soundlore if later cleared|
|Soundlore [own data](https://github.com/aydearcas/Soundlore/blob/45281c6ee20d99817034def445baf5962b174e8b/DATA-LICENSE.md)|concept ID, synonyms, definitions, SKOS, profiles, temperature|author and AI assistance → File|0 claimed|Design comparison only pending expert validation|
|AcousticBrainz [Discogs](https://mtg.github.io/acousticbrainz-genre-dataset/)|recording and group MBIDs, genre/style|album propagation → Zenodo TSV File|4|Documentation only, inherited evidence, upstream API distinction needs review|
|AcousticBrainz [Lastfm](https://mtg.github.io/acousticbrainz-genre-dataset/)|same IDs, track labels|historical user tags → Zenodo TSV File|4|Documentation only, live service excluded|
|AcousticBrainz [Tagtraum](https://mtg.github.io/acousticbrainz-genre-dataset/)|same IDs, track labels|beaTunes tags → Zenodo TSV File|4|Documentation only, historical matching uncertainty|
|AcousticBrainz [AllMusic](https://mtg.github.io/acousticbrainz-genre-dataset/)|album annotations|editorial → File|U|Excluded, scientific NC agreement and special publication credit|
|Discogs [API](https://support.discogs.com/hc/en-us/articles/360009334593-API-Terms-of-Use)|release title, date, track list, credits, versions|contributors → releases|0+D|Named CC0 categories, API restrictions still apply, deferred|
|Discogs [styles](https://support.discogs.com/hc/en-us/articles/360005055213-Database-Guidelines-9-Genres-Styles)|release/master genres and styles|contributors → releases/masters|U+D|Not expressly listed in CC0 enumeration, no calls or joins|
|Discogs [restricted](https://support.discogs.com/hc/en-us/articles/360009334593-API-Terms-of-Use)|images, user, marketplace|third parties → API|U+D|Excluded|
|[MetaBrainz genre-matching](https://github.com/metabrainz/genre-matching)|code, mapping CSVs and snapshot|manual + inferred + historical tags → Code/File|U|No explicit grant found, study only|
|[OpenNoise](https://github.com/h0rv/opennoise)|code, graphs, memberships|mixed data and inference → Code|U|No root license found, no transfer|
|[Soundlore](https://github.com/aydearcas/Soundlore/blob/45281c6ee20d99817034def445baf5962b174e8b/LICENSE)|build and viewer code|authors → Code|G AGPL-3.0|Concepts only|
|[Picard](https://github.com/metabrainz/picard/blob/d1de24eac05d1adb5a30cd8822ec64ae3b8075ea/picard/track.py)|tagging code|authors → Code|G GPL-2.0-or-later|Concepts only|
|[Beets](https://github.com/beetbox/beets/blob/53172a1e2ba1b4d9d038b5dc47cbbc7a947af0d7/LICENSE)|matcher|authors → Code|M|Study only, dependencies separate|
|[FMA](https://github.com/mdeff/fma#acknowledgments-and-licenses)|track labels, genre hierarchy|FMA → File|B|Possible separate benchmark, no audio|
|[Open Music Taxonomy](https://github.com/Sermilion/open-music-taxonomy/blob/master/LICENSE.md)|taxonomy JSON / prose|authors → File|0 / B|Compare traits, Apache-2.0 validators separate|
|[ListenBrainz](https://listenbrainz.readthedocs.io/en/latest/users/api/)|listens and mappings|listeners → API|U|Skip, check remaining/reset headers if revisited|
|[MTG-Jamendo](https://mtg.github.io/mtg-jamendo-dataset/)|track tags|Jamendo → File|U|Exclude pending usage review, commercial licensing gate|
|[Million Song Dataset](https://millionsongdataset.com/)|track metadata and features|Echo Nest → File|U|Skip, subset terms unresolved|
|[LCGFT](https://www.loc.gov/aba/publications/FreeLCGFT/freelcgft.html)|genre/form terms|catalogers → File|U|Terminology comparison only|
|Project [fixtures](../../research/)|authored graph, selections, tests and code|original → local|M|No bundled music, provider facts retain separate terms above|
