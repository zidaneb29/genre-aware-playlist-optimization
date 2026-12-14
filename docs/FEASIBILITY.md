# Spotify decision record · 13 December 2026

**Proceed with independent data only.** This is an engineering gate, not legal clearance. No account or dashboard access. Recheck before enabling a connector.

## Independent and conditional tracks

**Track A can proceed in authorized phases** with synthetic and independently licensed inputs, classification, optimization, hierarchical editing, maintenance and a synthetic demo. Use free resources only.

**Track B remains blocked**, including authorization, reads, matching, real optimization, local-file moves, account-linked storage and execution. Neither native behavior nor endpoint documentation grants policy permission. Obtain authoritative answers before enabling affected operations.

1. Does III.13 allow deterministic genre organization, including grouping and detecting misplaced blocks?
2. Do III.5 and III.9 allow matching Spotify artist and recording identities to independent genre sources, locally or by lookup?
3. Which minimal ordering, addition and reconciliation fields may be processed or retained, for what purpose and how long?

## Which rules apply?

The [December 8 announcement](https://developer.spotify.com/blog/2026-12-08-updates-to-spotify-for-developers) maps Development Mode to Personal now. It specifies January 7, 2027 for existing developers continuing use. The published [policy](https://developer.spotify.com/personal/documentation/policy) is dated January 7. [Terms](https://developer.spotify.com/terms) and policy are the forward release baseline. Registration/acceptance date unknown. The old policy URL now shows January text. We did not authenticate an archival agreement governing the interim. Verify accepted terms directly, especially for new registrations. No assumed grace period or permission today.

| Proposed use | Decision under published rules |
|---|---|
| Sort, resolve distinct recordings, infer genres, measure coherence or detect structure from Spotify metadata | Policy III analysis restriction (item 13) is broad enough to block reliance on these operations. Ask Spotify specifically whether transient user-directed grouping, matching and ordering qualify as analysis and whether derived labels or occurrence mappings may exist. Determinism and consent do not settle this. |
| Benchmark Spotify content, profile users, train or feed a model | Exclude. Use authored synthetic cases or separately cleared corpora for evaluation, including screenshots. No behavioral analytics. |
| Resolve Spotify names or identifiers against other services | Block both outbound lookups and enrichment pending clarification of restrictions on integration with other content and data transfer. User-directed portability exception for own playlists does not establish enrichment rights. Offline joins also need review. |
| AI development | Terms on AI tools limit permitted platform inputs to documentation, samples and APIs for development, subject to session-only handling, no model improvement or onward disclosure and possible reporting. Verify provider controls before supplying platform materials. Never input content, tokens, callbacks, logs or personal fixtures. Keep an inventory of tools and uses. |
| Temporary operational state | Terms restrict local content caching to narrow temporary needs. No durable Spotify payloads, historical snapshots, identity links or derived indexes by default. Seek explicit basis and expiry for each field, including recovery state. If safe recovery requires impermissible storage, disable execution. |

Before authorization, provide privacy notice, purpose and scope choices, secure processing, disconnect and deletion controls. Stop access immediately on revocation and purge credentials, linked records, caches and copies immediately by design (published policy I sets five days). No third-party telemetry. For permitted displays follow [branding](https://developer.spotify.com/personal/documentation/policy) including Spotify attribution with marks, item links, intact art and required classifications. No implied endorsement, standalone metadata redistribution or streaming.

## Personal API contract to verify later

- [Access tiers](https://developer.spotify.com/personal/documentation/web-api/concepts/access-tiers) requires a Premium owner and lists owner plus five invited users, whereas the announcement says five users. Use owner only pending dashboard verification. Public integration requires separate eligibility and approval. Publish a synthetic demo only. Source distribution of an independent engine is separable from permission to distribute an integration. Review terms including open-source conditions before shipping an adapter. Never pool credentials or rotate registrations for capacity.
- [PKCE](https://developer.spotify.com/personal/documentation/web-api/concepts/authorization-code-pkce-flow) with system browser, fresh random verifier, S256 challenge, single-use state tied to local session, short timeout and [registered numeric loopback](https://developer.spotify.com/personal/documentation/web-api/concepts/redirect_uri). Bind only loopback, validate host/path/state, suppress access logs, exchange code server-side, keep tokens in memory. No client secret. [Scopes](https://developer.spotify.com/personal/documentation/web-api/concepts/scopes) include playlist-read-private and playlist-read-collaborative as needed. Later request playlist-modify-private or playlist-modify-public according to visibility, separately from read consent.
- [Playlist rules](https://developer.spotify.com/personal/documentation/web-api/concepts/playlists) distinguish link visibility from edit rights. Spotify-owned item lists return 404. Collaborative access can permit item edits, owner controls details. Start owner-only. Never infer permission from a count or public flag. Treat 401 as authorization failure, 403/404 as blocked, never as empty.
- GET /v1/me/playlists for selection, GET /v1/playlists/{id} for snapshot_id before and after [GET /v1/playlists/{id}/items](https://developer.spotify.com/personal/documentation/web-api/reference/get-playlists-items). Offset paging, documented 1–100 default 100. Consume items[].item by type and wrapper is_local. Check next, offset, stable total and completeness. Reject cycles, unsupported shapes or version drift. Preserve null/unplayable slots. Confirm episode inclusion and relinking on controlled data before relying on positions.
- [Update items](https://developer.spotify.com/personal/documentation/web-api/reference/reorder-or-replace-playlists-items) PUT on that items path. Only range_start, range_length, insert_before (zero-based pre-move gap) and snapshot_id. Never send uris. [Local files and snapshots](https://developer.spotify.com/personal/documentation/web-api/concepts/playlists) document sparse local metadata, null IDs, local URI, positional reorder support and inability to add them via URI. Snapshots up to 20 changes old may merge. **No compare-and-swap guarantee.** Re-read around each move, compare expected full sequence and version, stop on ambiguity. Neither atomicity nor exact rollback is guaranteed.
- [Personal quotas](https://developer.spotify.com/personal/documentation/web-api/concepts/rate-limits-personal) are shared across owner's apps. On 429 with QUOTA_EXCEEDED pause affected endpoints through Retry-After and require manual resumption. Ordinary 429 without reason permits bounded read retries after header seconds. Missing delay or unknown reason stops. On ambiguous write outcome reconcile first, never blindly retry. Budget reads plus verification before execution.

## Addition time and incremental scope

The [Personal Get Playlist Items reference](https://developer.spotify.com/personal/documentation/web-api/reference/get-playlists-items) documents items[].added_at on the wrapper as a date-time for the track or episode's addition. Some very old playlists can return null. Include it in field projections. Actual account coverage, local-file coverage and precision are untested.

For latest N eligible occurrences, inspect the complete stable population and rank by instant descending. For a date ask for a time zone and show the exclusive cutoff. If values are missing, invalid or ambiguous, separate them and require review or manual selection. Offer all ties at the N boundary or let the user choose. Never substitute position. A timestamp identifies neither a unique occurrence nor the previous state of the list.

If permitted, one expiring UTC completion time per account and playlist could suggest newer occurrences without storing past orders. Advance only after verified success covering the whole relevant population, never after partial selection, cancellation or uncertainty. Review boundary ties and possible clock skew. Removals leave no row, re-additions can look new, duplicates can share times and external reorders can preserve them. Always revalidate current revision and membership within the session. Without clearance retain no marker. The same policy gates apply to transient analysis.

See [independent metadata](METADATA.md) and [phase evidence](phases/PHASE_00.md).
