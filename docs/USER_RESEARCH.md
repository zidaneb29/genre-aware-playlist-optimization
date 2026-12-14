# Public signals · sampled 2026-12-13

Targeted qualitative searches across Spotify Community, Reddit, GitHub and stores. Counts are visible snapshots, not unique users. Missing dates, votes or resolution are unknown. No prevalence or causal claims.

| Evidence | Observation and status | Product implication |
|---|---|---|
| [Dividers](https://community.spotify.com/forum/en/discussion/5787169/dividers-sections-for-playlists) and [sections](https://community.spotify.com/forum/en/discussion/5461619/sections-within-playlists) | Repeated request for named boundaries and moving contents together. First shows Live Idea text under an archived breadcrumb. Shipping status unclear. | High feasibility in editor. Distinguish a section inside one order from a folder of playlists. |
| [Undo](https://community.spotify.com/forum/en/discussion/6097834/undo-changes-to-a-playlist), May 27 2024 | User reports disrupted Liked Songs order. Adjacent problem, no evidence of an API rollback. | High for draft undo, conditional for remote restoration. Show before/after and reset. |
| [Large list](https://www.reddit.com/r/spotify/comments/1vl3t9w/organizing_a_huge_playlist_advice_needed/), Aug 11 2026, +2 on sampled reply | Desktop shift-select workaround, mobile friction. [Organization habits](https://www.reddit.com/r/spotify/comments/1ejtwv6) include manually placing additions between styles. | Search, range selection and move-to controls are feasible. Test insertion previews against manual placement. |
| [Missing locals](https://www.reddit.com/r/truespotify/comments/1dja844), Jun 19 2024, +6 | Poster reports local entries missing while files remain accessible. Cause unknown. | Count locals before and after, block unsafe writes. Does not prove reorder failure. |
| [Music Assistant mobile #1014](https://github.com/music-assistant/mobile-app/issues/1014), Sep 17 2026 | Closed as not planned. Discussion distinguishes display sort and server order. Different ecosystem. | Label preview vs saved order, expose unsupported actions. |
| [Playlist Maker review](https://apps.apple.com/us/app/playlist-maker-for-spotify/id1489280730?platform=ipad), Sep 8 2024, US listing | One crash report after switching apps. [Maestro](https://chromewebstore.google.com/detail/playlist-maestro/abkklcpopjeonoojhpdadhebjmkhhlgm) showed only three ratings. | Low-strength reliability signal. Test interruption before adding persistent autosave. |

Evidence for exact distinct-recording semantics, genre granularity, artist locks and automated new-song placement is mainly the project brief and competing controls. Validate with synthetic tasks before expanding scope. Ask participants to find an artist, place an addition, move a section and recover from a mistaken edit on phone and desktop. Measure completion, misplacements and mistaken beliefs about what was saved. No private playlists required.

This sampling remains preliminary. The [native audit](NATIVE_FEATURE_AUDIT.md) updates the historical undo and section signals with one account's experience and official History guidance. Revisit Spotify Community, Reddit and GitHub issues separately when a specific design choice needs more evidence.
