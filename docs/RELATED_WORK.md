# Related work · 2026-12-13

**Follow-up · 2026-12-14.** The [implementation and prior-art audit](PRIOR_ART_AUDIT.md) revisits these samples at the original pins, checks the six new leads and separates research comparisons from reuse decisions. Start there for evidence dependence, taxonomy acquisition, matching, move planning, sequencing experiments and the verification record. The dates and pending questions below describe the original survey.

See [Phase 2A source inspection](phases/02A_SOURCES.md) for pinned Beets, Picard, OpenNoise, Soundlore and MetaBrainz findings, including shared annotation lineage.

Source sample by repository, not a runtime audit. Each link pins the inspected file and revision. Dates are GitHub pushed_at (activity signal only). License is GitHub's detected repository license. None detected means no reuse clearance. MIT copies require license and copyright retention. MPL files carry source and notice obligations on distribution. No code, data or assets imported. No project demonstrated Personal-tier end-to-end compatibility in this review.

| Source | Last push · license | Finding and decision |
|---|---|---|
| [hoeci/sort-play](https://github.com/hoeci/sort-play/blob/186fc474f3bbef63f1ebe567f7c2db6115b287ce/sort-play.js) | 2026-12-13 · MIT | Spicetify JS extension with separate genre-source settings for artist and track displays and random genre history. Study source visibility. Reject client dependency and cross-service assumptions for Personal Web API. |
| [valentjn/shufflr](https://github.com/valentjn/shufflr/blob/7ea64865a290d55412edf2808c67bfc28eb2cc55/src/shufflr/shuffling.py) | 2022-11-19 · MPL-2.0 | Python distance matrix, routing callback and guided local search over tracks with optional truncation. Study solver comparison only. Old integration predates items schema. Track truncation violates conservation, dense storage scales quadratically. |
| [consecrated-hammer/playlistpolisher](https://github.com/consecrated-hammer/playlistpolisher/blob/1c38f24fee83ca2a9c49c367c38889fa0e446a7e/backend/app/routes/sort.py) | 2026-12-03 · MIT | Playlist Polisher separates a Python sort route and session manager from services. Tree includes backups, schedules, caches and AI routes. Study session boundaries. Route alone proves neither current endpoint support nor safe local recovery. Reject those storage assumptions. |
| [arlq-raphael/spotify-playlist-sorter](https://github.com/arlq-raphael/spotify-playlist-sorter/blob/a98d1064c40e76e93d960cc5d8a57859fec2bed6/src/spotify_sorter/classify.py) | 2026-08-09 · MIT | Configurable Python classifiers use substring buckets and distinguish missing from unmatched genres. Adapt that distinction conceptually. Substrings can collide, bucket membership is not distance. Provider and library modules merit later review before assuming API compatibility. |
| [vtietz/listmagify](https://github.com/vtietz/listmagify/blob/b78478e563d7c49c1dd06e4a92dacb714514d744/app/api/_shared/provider.ts) | 2026-12-06 · undetected | Next.js request provider hints and playlist/provider compatibility guard. Study explicit mismatch errors. Multiple providers complicate separation. Guard does not establish scope or pagination support. |
| [simkin/spotify-sorter](https://github.com/simkin/spotify-sorter/blob/3f897415bf047798663decf165b316086401a01a/spotify_fav_sorter.py) | 2026-07-10 · undetected | Python liked-track utility loads genre categories, state and overrides, optional Shazam path. Study correction precedence. Genre playlists differ from one permutation. Reject external transfer and unrestricted state. Fetch compatibility unverified. |
| [byigitt/spotify-playlist-editor](https://github.com/byigitt/spotify-playlist-editor/blob/2508753abcd09740fc3237aa73d91a0ab3a527f7/server/src/helpers/reorder.ts) | 2026-06-10 · undetected | TypeScript job helper delegates to SDK reorderTracksInPlaylist and chains returned snapshots, initially undefined. Study range batching. Require initial version and independent reconciliation. Check actual SDK route before relying on it. |

GitHub public API reached its anonymous limit during revision cross-checks. Pinned raw source reads succeeded for all seven. No claim of maintainership, security or license clearance beyond these signals.

## Product comparisons

Public descriptions only, no login, code rights or current operability inferred. Compare [PlaylistPro's lab](https://playlistpro.pro/playlist-lab/) artist genre and key controls with the need to identify recording fallbacks. [Organize Your Music](https://organizeyourmusic.playlistmachinery.com/) offers attribute exploration. Borrow discoverability, avoid assuming legacy audio attributes. [Smarter Playlists](https://smarterplaylists.playlistmachinery.com/) wires sources and transformations into programs. Templates might later capture preferences without a programming UI. [Playlist Maestro](https://chromewebstore.google.com/detail/playlist-maestro/abkklcpopjeonoojhpdadhebjmkhhlgm) markets sorting, shuffle and locks. Clarify what a lock protects. None of these pages establishes duplicate-safe continuity plus incremental repair. That is a testable distinction, not a novelty claim.

## Methods worth testing

- [Bittner et al., ISMIR 2017](https://archives.ismir.net/ismir2017/paper/000086.pdf) separate sequencing from audio transitions. Use the path analogy, omit audio and mixing. [Schweiger et al., 2021](https://archives.ismir.net/ismir2021/paper/000077.pdf) investigate sequence in user playlists. Test preservation against human judgments instead of assuming every sequence needs improvement.
- [Genre similarities from tags](https://archives.ismir.net/ismir2021/latebreaking/000040.pdf) suggests soft neighborhoods. Co-tagging can reflect popularity and ambiguity. Start with reviewed synthetic edges. No Last.fm dependency.
- Study [beets matching configuration](https://github.com/beetbox/beets/blob/master/docs/reference/config.rst) for separate mismatch costs and [dnd-kit multiple containers](https://github.com/dnd-kit/docs/blob/master/presets/sortable/README.md) for hover projections. These are moving documentation leads, not pinned dependencies. Verify versions, licenses and keyboard support before adoption. Drag previews should never commit on hover.
- For incremental edits compare stable insertion with constrained path repair. Longest common subsequence gives a preservation diagnostic on unique occurrences, not a minimum range-move count. No inspected source established a safe general solution for ambiguous duplicate histories.

## Targeted follow-up by phase

These are research questions, not confirmations of support. Use the pinned starting points above, then recheck current revisions, API compatibility, licensing and attribution before reuse.

- Phase 1 — Examine Playlist Polisher session boundaries and failure recovery, and Spotify Playlist Editor positional move planning and range batching.
- Phase 2 — Inspect Sort Play genre classification and taxonomy, arlq-raphael's Spotify Playlist Sorter MusicBrainz, Discogs and other free provider adapters, and beets entity matching and mismatch scores.
- Phases 3–4 — Compare Shufflr distance functions and optimization methods against independent baselines.
- Phases 5–6 — Investigate Listmagify hierarchy, dragging and large-list performance, dnd-kit accessible multi-container sorting and simkin's Spotify Sorter manual classifications and custom categories.
