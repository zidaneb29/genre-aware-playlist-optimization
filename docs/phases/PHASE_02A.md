# Phase 2A · independent metadata feasibility · 2026-12-13

**[Final Phase 2A decision](02A_FINAL.md) — research accepted. Offline-only Phase 2B requires separate approval.** The previous conclusions below describe earlier gates.

**Phase 2B remains a no-go.** The [targeted follow-up](02A_FOLLOWUP.md) verified five album tracks within Wikidata and found direct genre statements on two. No regional recording or controlled version pair passed. MusicBrainz remains stopped. The original measurements below are retained as historical evidence. Track B remains blocked by [policy questions](../FEASIBILITY.md).

The reported external 52-test run and recount of P136 statements lack execution records. The original local study recorded 46 statements, 22 with references. The follow-up corrected missing English label and non-value handling, added a private request ledger and [24-target crosswalk](../../research/crosswalk.csv), and passed 65 offline tests locally. The follow-up report records the new 15 requests, endpoint restrictions, adjudication and archive recommendation. Old commands below describe the original run only.

[Rights ledger](02A_RIGHTS.md) · [Pinned implementation and archive review](02A_SOURCES.md) · [Expanded evaluation and gates](02A_EVALUATION.md) · [Research files](../../research/)

## Objective and frozen population

Test whether free independent sources can identify artists and recordings and provide attributable stylistic evidence. [Smoke CSV](../../research/smoke.csv) row numbers 1–12 identify artists, a/b the two intended recordings. Frozen before requests, LF SHA-256 dbae17995336f97e0ab2d9c28931adde7849c003a4f7bd89522b4d09b142ae8b. Two artists each test mainstream version pairs, niche sparsity risk, specialized electronic variants, regional language and spelling, career shifts and ambiguous names. Air is a homonym, Lorde a stage-name control. Creep tests a proposed single/album equivalence. Neither that equivalence nor any performance, credit order or stylistic departure is assumed proven.

Expected identities were textual. [ID crosswalk](../../research/ids.csv) records subsequently discovered QIDs and only the independently checked MBID. Artist candidates came from specific English sitelinks before artist claim reads. Confirmed reverse sitelinks and descriptions after retrieval, before scoring. The control checked just ID and name, although full entity responses could contain other claims. No example changed. Recording verification fell short of the intended verified-ID design. This is a purposive availability check, without independent genre truth.

## Measured request ledger

Hard ceiling 200 public music metadata calls. Predeclared MusicBrainz 90, Wikidata 40, all others zero. Used **2 + 23 = 25**, including controls and validation repeats. Counts exclude documentation, code, repository trees, software and archive inventory research. No audio or historical archive requests. Serialized HTTPS with identifying project URL, connect timeout 6 s, socket response timeout 12 s per operation, 4,000,000 byte acceptance limit, no redirect following. Pilot waits 2 s before each request. Detailed timings remain private.

|Stage and endpoint|Attempts|HTTP / validation|
|---|---:|---|
|MB /ws/2/artist/b10bbbfc-cf9e-42e0-be17-e2c3e1d2600d?fmt=json|1|200 minimal schema and Beatles name/ID valid|
|WD /wiki/Special:EntityData/Q1299.json|1|200 minimal schema and Beatles name/ID valid|
|MB /ws/2/artist search, Beatles|1|503 with Retry-After, stopped provider, no retry or alternative endpoint|
|WD /w/api.php wbgetentities, artist sitelinks|1|200 returned 12 QIDs|
|WD Special:EntityData per QID|12|12 HTTP 200, ten accepted, two validation failures|
|WD wbgetentities reverse links and descriptions|1|200 confirmed 12 intended artists|
|WD wbgetentities genre labels|1|200 resolved 39 label IDs|
|WD wbgetentities song candidates, four titles per batch|5|200 each, 12 items and 8 missing results|
|WD same entity rechecks Q44190 and Q36153|2|200 each, repeated KeyError at 136256 and 370888 bytes|

No other Retry-After observed. Only presence was recorded, so delay on the 503 is unknown. No further MB access this run. Missing required key unspecified, no raw payload saved. Avoid attributing this to the provider without schema diagnosis. Stage budgets are per invocation. The cumulative ledger and cross-stage stops were supervised manually.

## Observed results

[Results](../../research/results.csv) join by key to the crosswalk. Artist claims are WD P136 statements on artist entities, with unknown original lineage beyond the claim and its reference count. Retrieve revision-specific records for future audit. Example QIDs illustrate specificity only. All 46 observed genre statements had normal rank, 22/46 with at least one reference. Reference content and independence unverified.

|Artist outcome|Count|Interpretation|
|---|---:|---|
|WD identity via sitelink and description|12/12 (100%)|No automatic resolution precision tested|
|Valid genre response|10/12 (83.3%)|Radiohead and Beyoncé failed validation twice each|
|Any direct label|10/10 valid (100%)|0/10 empty|
|Stylistic label present|9/10 valid (90%), 9/12 planned (75%)|4 specific with a referenced specific example, 1 specific but unreferenced, 4 broad|
|Only regional|1/10 (10%)|Nass El Ghiwane returned music of Morocco|
|MB genre reads|0/12 attempted|Transport stop before evidence|
|Recording identity verified|0/24 (0%)|All unresolved, none dropped|
|Recording direct / release / artist fallback used|0 / 0 / 0 assignments across 24 targets|0 verified denominator, coverage undefined at every level|

Specificity is exploratory human-readable triage, not a formal taxonomy or accuracy score. Examples include dubstep versus broad ambient or pop. Nine stylistic artist rows could supply context for 18 slots, but no recording inherited these labels. Combined observed artist yield equals direct yield. Source disagreement and marginal independent coverage are undefined with zero paired valid genre reads. Several genres can coexist without conflict. Aphex Twin had 16 active P434 claims. Stromae had one normal and one deprecated. Never merge these IDs automatically.

[Title probes](../../research/titles.csv) cover 20 distinct search pages. Four alternate versions share the first target's title probe. Candidate cells in results record tentative page matches, not verified versions. Missing denotes a missing sitelink candidate, never an empty genre list. Batch order was not treated as identity. Some candidates lack an English label and need manual confirmation. None of the 12 returned items provided P4404. No release or compilation inference. No rights-blocked response among attempted lookups. Deferred channels are outside denominators.

## Provider decisions and proposed contracts

* [MusicBrainz API](https://musicbrainz.org/doc/MusicBrainz_API) remains the first identity candidate. Retain ordered credits, credited spellings, aliases and disambiguation. [Recording](https://musicbrainz.org/doc/Recording) identifies audio across tracks and editions. A release is one edition, a release group clusters related editions, a work represents composition. [ISRC](https://musicbrainz.org/doc/ISRC) is supporting evidence only. Preserve [merged MBID redirects](https://musicbrainz.org/doc/MusicBrainz_Identifier) and revalidate entity type. Query genres separately on artist, recording, release and group. [Genres](https://musicbrainz.org/doc/Genre) filter community tags through a vocabulary. [Votes](https://musicbrainz.org/doc/Folksonomy_Tagging) can be negative and do not calibrate confidence. The historical import makes even recording-attached tags potentially album-derived.
* [Wikidata](https://www.wikidata.org/wiki/Wikidata:Data_access) supports small structured reads. Separate [P434](https://www.wikidata.org/wiki/Property:P434), [P4404](https://www.wikidata.org/wiki/Property:P4404) and [P435](https://www.wikidata.org/wiki/Property:P435). Check type, qualifiers, [rank](https://www.wikidata.org/wiki/Help:Ranking), source and time before accepting a claim. Exclude deprecated claims and review competing active claims. Identified unauthenticated bots currently listed at 200/minute, maximum three concurrent recommended. Use one. Avoid [WDQS](https://www.mediawiki.org/wiki/Wikidata_Query_Service/User_Manual/en) scans, 60 s processing per 60 s per client and 429 controls. No SPARQL used.
* Soundlore is a convenient graph candidate and dependent artist source. AcousticBrainz could recover older evidence but incremental utility is unmeasured. Do not download either now. [Source inspection](02A_SOURCES.md) covers exact inventory, method limitations and SQLite design. Discogs [genres/styles](https://support.discogs.com/hc/en-us/articles/360005055213-Database-Guidelines-9-Genres-Styles) could help at release/master level. Current developer reference access did not establish numerical limits, authentication by endpoint or field rights. Require all three before use.
* ListenBrainz adds listening behavior rather than independent genre review. FMA offers a separate hierarchy, Jamendo mixed tag types, Million Song historical features with limited current identity value. Open Music Taxonomy separates traits and types. LCGFT and Soundlore illustrate controlled terms and cross-references. Defer these alternatives under [field decisions](02A_RIGHTS.md). No live Last.fm.
* For 2B after authorization, isolate provider parsing and retrieval from immutable domain values. Preserve Key per occurrence, Item.catalog separately from Item.recording, and first Credit identity. Start with reviewed IDs, generate candidates via aliases and Unicode search, check duration, edition and version conflicts and runner-up separation. Never silently promote a guest or infer distinctness from title. Preserve unresolved frequency. Keep local entries separate.
* For 2C, singleton evidence order is direct recording, historical track, verified release, labeled artist proxy, manual or Unknown. Multiple distinct recordings use reviewed career evidence, diverse releases across eras, aggregated recordings, partial-career proxy, manual or Unknown. Repeats never add votes. Scoped explicit corrections take precedence and stay reversible. Keep match certainty separate from source, lineage, directness, completeness, freshness, specificity, conflicts and abstention reason. Deduplicate editions and dependent observations before aggregation.
* [Synthetic graph](../../research/graph.json) uses child-to-parent edges, two parents and separate fusion assertions. Roll d up to c and then a/b without double-counting paths. Alias weave maps to c, step needs review, glass swing remains unmapped. Component e/f is disconnected. Exclude descriptors. Compare [MB relations](https://musicbrainz.org/relationships/genre-genre) and reviewed WD P279 edges with stable IDs, alias language and regional scope. Reject hierarchy cycles. Influence is directional history, fusion needs multiple inputs, neither establishes similarity. Defer distances and disconnected penalties to independent Phase 4 comparisons.

## Technology assessment

[SQLite](https://sqlite.org/copyright.html) public domain via sqlite3 and standard library HTTP, csv, bz2 and JSON suffice for this scale. No packages installed. PyPI metadata snapshot below permits Python 3.12 by declared ranges, without wheel or runtime testing. Preserve applicable notices and review transitives before adoption.

|Candidate|License and observed version|Decision|
|---|---|---|
|[httpx](https://pypi.org/project/httpx/)|BSD-3 0.29.0|2B only if pooling and timeout controls justify HTTP stack maintenance|
|[RapidFuzz](https://pypi.org/project/RapidFuzz/)|MIT 3.14.7|2B compare against difflib if candidate cost matters, native wheels|
|[musicbrainzngs](https://pypi.org/project/musicbrainzngs/)|0.7.1 BSD-2 metadata plus ISC classifier|Defer wrapper, review bundled licenses and current genre support first|
|[NetworkX](https://pypi.org/project/networkx/)|BSD-3 3.7|2C graph diagnostics if adjacency sets prove awkward, object memory cost|
|[Pydantic](https://pypi.org/project/pydantic/)|MIT 2.14.4|2B consider strict nested schemas after failure analysis, compiled core and update costs|
|[Polars](https://pypi.org/project/polars/) and [DuckDB](https://pypi.org/project/duckdb/)|MIT 2.2.0 and MIT 2.0.1|Defer native columnar transforms and analytical scans until SQLite bottlenecks measured|

## Reproduction and review

Windows 11 build 26100, bundled CPython 3.12.16, SQLite 3.53.1. py -0p found no registered Python. From checkout root with the bundled interpreter as python, baseline python -B -m unittest passed 43. After changes python -B -m unittest -v passed 52 including nine new offline tests in 0.872 s. python -B benchmark.py reproduced moves 0, 0, 90, 93, 987, 9983 at 0, 1, 100, 101, 1000, 10000 slots. No randomness.

Live commands executed once per stage during incremental diagnostic development. Before any future live run renew budgets, inspect current limits and honor prior stops. No automatic resume. Executed python -B research/probe.py --live followed by python -B -m research.pilot --live STAGE for artists (stopped), links, wiki, verify, labels, songs, inspect in order. Label IDs and recheck keys are specific to this run. Removed unused lookup branches afterward. Current observations may change.

Independent reviewers should check rights, the selection and candidate crosswalk, failed schemas, artist specificity, version evidence, graph semantics and expanded split before approving any next phase. Request a separate bounded identity follow-up before engineering. Complete archives, private storage, publication and later phases require separate authorization.
