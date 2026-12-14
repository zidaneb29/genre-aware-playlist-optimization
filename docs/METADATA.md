# Independent genre evidence · 13 December 2026

[Phase 2A is accepted](phases/02A_FINAL.md). Offline indexing and retrieval were demonstrated. General recording identity remains unresolved. Live MusicBrainz access stays stopped pending clarification.

The [Phase 2A follow-up](phases/02A_FOLLOWUP.md) measured Wikidata statements on 2/5 provisionally identified album tracks. MusicBrainz recording coverage remains undefined. See the [rights ledger](phases/02A_RIGHTS.md). Treat historical imports and MusicBrainz tags as potentially dependent.

No provider receives Spotify data. Independent examples only. Free access, reusable facts and permission to redistribute a dataset are distinct. Live Last.fm excluded by project choice, without relying on a universal pricing claim.

| Candidate | Evidence and feasibility | Operational and license boundary |
|---|---|---|
| [MusicBrainz](https://musicbrainz.org/doc/MusicBrainz_API) | First candidate for MBIDs, artist credits, aliases, recording ISRC candidates and release relationships. inc=genres filters community tags by the recognized vocabulary. Query the actual entity. An artist tag does not label each recording. | [Identifying user agent and average one request/s per IP](https://musicbrainz.org/doc/MusicBrainz_API/Rate_Limiting). Serialize below that ceiling, stop on persistent 503. [Dump documentation](https://musicbrainz.org/doc/MusicBrainz_Database/Download) distinguishes CC0 core from BY-NC-SA 3.0 derived data including user tags. Keep genre associations separate, attributed and outside MIT fixtures. Verify API field terms and share-alike obligations before caching or publishing. |
| [Wikidata](https://www.wikidata.org/wiki/Wikidata:Data_access) | Second choice. Join verified artist MBIDs via P434, inspect P136 genre, P279 subclass edges and references. A song concept or composition need not be a recording. Expect gaps, conflicting ranks and multiple parents. | Structured facts CC0. Cache selected facts with QID, revision and provenance, exclude media/text. Prefer small entity reads, [query service](https://www.wikidata.org/wiki/Wikidata:SPARQL_query_service/API) subject to throttling. Honor 429, avoid broad graph walks. |
| [ListenBrainz](https://listenbrainz.readthedocs.io/en/latest/users/api/) | Mapping leads, listening events and popularity are not independent genre judgments. No user-history need. Defer. | Respect X-RateLimit-Remaining and Reset-In. No caching or redistribution until endpoint and upstream licenses reviewed. |
| [Discogs](https://support.discogs.com/hc/en-us/articles/360009334593-API-Terms-of-Use) | Release/master genres and styles may help identify a pressing. Weak on compilations. Defer credentials and integration. | Separate CC0 fields from restricted content. Store only as necessary, display freshness within six hours of source changes, review credit/link rules. Verify current account limits before use, stop on throttle. |
| Authored synthetic taxonomy | First test source. Include overlapping styles, disconnected nodes, ambiguous credits, remixes, missing tags and conflicts. | Version and license independently. No reference dump, art or paid service required. |

See Phase 2A for Wikimedia limits. Discogs ceilings remain unresolved. No default cache for uncertain fields. The Beatles served as a Phase 0 control and later as one frozen Phase 2A artist.

## Resolution contract

1. Preserve source identity and raw credit order in the permitted working session. Match stable identifiers first. Normalize Unicode, punctuation and case for candidate search only. Keep version descriptors. Cross-check title, artist credits, duration, release context and live/remix qualifiers. A shared ISRC alone is insufficient. Competing matches or homonyms require review. Never join by normalized name alone.
2. Record source, entity kind and ID, evidence level, observed date, license, votes if present, taxonomy revision and conflict reasons separately from identity certainty. Missing evidence differs from an unmapped tag. Neither similarity nor votes are calibrated probabilities.
3. For recurring artists prefer reviewed whole-career tags, corroborated by a diverse sample of independent releases across eras when allowed. Deduplicate editions and cap contributions per release group. Mark partial coverage. Never multiply stylistic weight by playlist duplicates. For singletons prefer recording evidence, then clearly marked matched release, then artist proxy. Reject misleading compilation inference. Keep mixed or unknown if unsupported.
4. Use the [expanded evaluation design](phases/02A_EVALUATION.md) after review. Keep tuning and evaluation artist-disjoint.
