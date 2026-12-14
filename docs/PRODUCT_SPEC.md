# Playlist organization contract

**The algorithm recommends an ordering. The user controls the ordering. Spotify receives the ordering.** The last step is conditional on clearance and confirmation. This is a specification, not shipped functionality. No recommendations of new music, generation, playback or DJ mixing.

## Population and invariants

A proposal is a permutation of input occurrences. Assign each slot a key (source, revision, ordered content digest, original index), independent of URI. Duplicate songs, identical local entries and null slots remain distinct. Never drop, replace or deduplicate. A new revision requires reconciliation, never blind reuse of indices.

1. Partition local entries first. Default stable local tail, excluded from eligibility and frequency. Optional integration requires confirmed stable artist identity, including a user-confirmed alias to a catalog artist. Warn that tags can be stale or ambiguous. Never assume name equality or audio availability. Unreleased tracks need no catalog recording if the artist resolves. Use tagged recording evidence when supported. Unresolved locals stay in the stable tail.
2. Exclude podcast episodes, audiobooks and chapters from genre optimization and artist frequency. Preserve non-music order. Where provider capabilities permit, offer separate app-level sections near the end before the local tail, using stable runs if types interleave. Audiobook and chapter playlist support is unverified. Keep unavailable, restricted, unknown and unresolved catalog entries in stable review order. Warn about relocation and block unsafe movement. Unknown genre alone does not disqualify an identified artist.
3. Primary means first credited artist with a valid identity **in the first slot**. Never promote a guest when the first credit is unresolved. A credited ensemble ID is its own artist. Features do not connect groups. Keep aliases separate absent verified equivalence or an explicit scoped correction. Recompute eligibility and frequency after corrections.
4. Keep one atomic block per eligible primary identity in original relative order. Count **distinct recordings** across the full eligible population, even for a partial edit. One recording with any number of occurrences is a singleton-recording block and uses recording evidence. Two or more proven recordings make a recurring artist and use predominant career styles per [evidence rules](METADATA.md). Show both counts or a lower bound. Continuity applies only to eligible entries.
   - Use verified recording links, version credits and scoped corrections. Matching titles or normalized names cannot establish equivalence. Different catalog IDs or releases alone cannot establish difference. A confirmed alternate take, live performance or remix is distinct. A remaster of the same performance and mix can share identity when corroborated.
   - If evidence cannot distinguish one recording from several, keep the block intact and mark frequency unresolved. Use Unknown in unified mode and a separate pending group after both populations in split mode. Offer manual resolution. Once two distinct recordings are certain, further ambiguous copies do not change the class.
5. Optimize all blocks jointly by default. Optionally partition recurring and singleton blocks and optimize independently, user chooses first population. Within each population use weighted style similarity and preferred starting style if available. Keep unsupported classifications in a visible Unknown section in first-seen order. Resolve ties by original first position then stable key. Record configuration, taxonomy, evidence version and any seed. A fixed input and configuration must reproduce the same proposal.
6. Prefer coherent genre runs at configurable granularity. Repeat a label when stylistic transitions or constraints justify it. Within each movable interval reverse run order and block order inside runs, preserving block internals and population precedence. Exclude protected sections and the local tail unless the user explicitly changes placement. Reject lock conflicts. Custom sections exist only in the app.

Example with letters denoting primary artists and numbers denoting original slots. Input A1, local-A2, B3, A4, episode5, B3-copy6. Default blocks [A1,A4] and [B3,B3-copy6], then [episode5], then [local-A2]. Confirmed integration changes A to [A1,local-A2,A4]. No ordering between A and B is implied without evidence. B remains a singleton recording despite two occurrences. A requires evidence about the recordings before choosing its classification.

Phase 1 implements no sections. Sparse local tracks remain distinct even without titles or credits. Malformed payloads stop ingestion. Preview can retain all valid slots. In simulation, only available local or catalog tracks can move within intervals bounded by fixed slots. A preview ordering that violates these boundaries cannot execute. Live permissions remain blocked.

## Workflow and precedence

| Mode | Protected structure | Resolution |
|---|---|---|
| Full | Membership, locks, artist blocks | Optimize unlocked blocks globally. |
| Incremental | Relative order of unaffected occurrences | Reinsert selected additions into compatible artist blocks in original within-block order. Choose least-cost legal gaps for new blocks. Reclassify only when evidence changes the distinct-recording class. Preview conflicts and style changes. |
| Structure-preserving | Locks and explicit boundaries | Detect coherent runs from low internal transition costs and contrasting boundaries, without history. Preview inferred boundaries as soft anchors. Higher preservation increases movement penalty. Keep original on ties. |
| Selective | Unselected positions and order | Optimize only whole blocks in selected ranges. For a split selection offer expanding scope, excluding that block or cancelling. |

Membership, permissions, explicit confirmation and complete identity accounting are absolute. Default locked sections freeze contents and positions. Future modes could protect membership alone, relative sequence without fixed indices, or absolute positions. Enforce selection and promised existing order together with artist continuity. If infeasible return a conflict, never silently relax one. Example A,B,A with fixed existing order requires permission to move B, unlock, explicitly accept a manual split or cancel. Only then score soft goals. Manual exceptions are labeled, scoped and reversible. No exception to safety gates.

## Selecting work without an archive

Start with explicit occurrence selection or an inclusive range of custom-order positions on the reviewed revision. For the latest N additions or additions strictly after a chosen date, use [timestamp safeguards](FEASIBILITY.md). Show candidates before moving anything. A permitted last-success marker may suggest additions since the prior run, never prove membership changes. Without it, offer manual scope or a date. Structure-preserving mode can suggest misplaced blocks from current neighbors alone. Never interpret a suggested move as proof of recent addition.

## Editor and recovery

Maintain immutable original, recommendation and editable draft. Expandable genre → artist → track tree. Drag or keyboard/touch move sections, groups across sections or tracks. Provide search, bulk selection, move-to, custom sections, rename/merge/split, undo/redo and reset to recommendation. Show evidence level, uncertainty and overrides. Warn before a split or manual change to internal order. Preserve focus on collapsed or virtualized lists. Compare original and draft with counts, changed positions, excluded slots, splits, corrections and conflict details.

Confirmation binds account, playlist, source revision and exact draft. Any edit or external drift invalidates it. Validate again before execution. Never clear or rebuild, even for recovery. Stop and reconcile on partial or uncertain writes. Keep only permitted temporary execution state. After verified success direct users to [native History](NATIVE_FEATURE_AUDIT.md) where available. No permanent applied-order archive or restoration interface.
