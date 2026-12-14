# Phase 1 · offline ingestion and safe execution foundation

**Phase 1 and its targeted corrections passed independent review and were approved for publication.** This development checkpoint covers offline simulation with authored synthetic data only. See the [acceptance criteria](../ROADMAP.md) and [Windows instructions](../../README.md).

The independent reviewer reproduced all 43 passing tests and every benchmark move count. A separate exhaustive check covered 1,549 feasible combinations of protected positions and target permutations through six occurrences. The reviewer found no protected-position violations. This additional check is separate from the repository test count.

## Contract and design decisions

The reader owns its source. Revision pairs a globally scoped source string (include owner namespace if needed) with a version string. Each key also binds the original zero-based position and SHA-256 of the full ordered item sequence. The digest uses newline-delimited compact JSON arrays of all validated fields including ordered credits. Snapshot construction recomputes it and permutation validation checks the complete key. Different parsed content under reused identifiers invalidates all previous keys. Equal parsed content reproduces identical keys. This does not authenticate the reader or detect unobservable differences between identical copies. The reader must never reuse a version for different content within a source. Re-reading an unchanged version reproduces keys. During simulated moves the original labels travel with their occurrences while the current revision advances independently. Reconciliation assigns new positions under the observed revision. Never match across revisions by position, name, timestamp or recording. Empty targets have no keys, so the plan still carries its source.

Frozen slotted values contain only validated immutable values and tuples. The reader copies synthetic inputs. Each wrapper requires a boolean local flag and an item, with optional added time (null or offset-qualified ISO timestamp to microseconds). Non-null items require kind, availability and an ordered artist list, possibly empty. Credits require a name and allow a nullable identity. Catalog and recording IDs are optional. Text fields are capped at 512 characters and must be nonblank except local titles. Nonlocal titles are required. Local titles may be absent, null, empty or blank. Missing titles become None. Empty credit lists and unresolved IDs are allowed without inventing labels. Supplied credits still require valid names. The parser rejects extra fields. This is a closed fixture schema.

- Available catalog tracks and structurally valid local tracks can participate in simulated moves. Local tracks require a track payload without a catalog ID. Credits can remain unresolved. The supported flag identifies track shape with local or catalog identity. The movable flag additionally requires availability. The default music_candidate flag requires a movable nonlocal track with a first-credit ID. This is a prerequisite only. No resolution, classification or section placement runs. The planner accepts an explicit ordering and makes no automatic placement decisions.
- Null items, restricted or unavailable tracks, episodes, unknown kinds and nonlocal tracks without catalog identity retain their positions for preview. Podcast episodes, audiobooks and chapters are recognized synthetic non-music types. All these protected slots stay at their original absolute positions. Pure permutation validation permits previews even when movement is infeasible. The planner rejects movement of a protected key and any crossing between intervals. Since the prefix algorithm only pulls the next desired key from that same interval, no intermediate move touches a protected slot. This grants no provider permission.
- MalformedSlot reports the raw failing index and aborts ingestion. A malformed row never becomes a valid unavailable item. No partial snapshot escapes.

The reader must return full 100-row pages except the final remainder, including one empty terminal page for zero items. A cursor is the exact revision and next aligned offset. The consumer derives and checks every expected successor, offset, length, total and terminal marker before accepting the final revision recheck. Limit 1,000 pages or 100,000 slots. Cursors cannot name URLs. This cannot detect a dishonest reader substituting rows under consistent headers and an unchanged version.

ReadFailure distinguishes ordinary throttle, transient service failure and terminal reasons. The injected virtual clock allows four attempts per read including the first, at most 10 integer seconds per delay and 20 elapsed virtual seconds across ingestion including revision checks. Bounds are inclusive. Check elapsed time before every invocation, on successful return and before advancing for retry. At exactly 20 seconds a zero-time operation can succeed. Ordinary throttle requires an explicit delay. Transient errors default to one second only if absent. Invalid, excessive or unaffordable delays stop without clipping. Quota, authorization, permission and unknown failures propagate immediately. Quota requires manual resumption after the restriction clears. There is no scheduler or automatic write retry.

## Positional semantics and proof

Move removes [range_start, range_start + range_length) and inserts before a zero-based gap in the original order. Zero and n are valid gaps. Either edge of the block leaves it unchanged. Interior gaps, booleans, nonpositive lengths and out-of-range coordinates fail. Forward insertion corresponds to subtracting length from the gap after removal. Backward insertion keeps the gap unchanged.

Equal length and distinct in-range keys from the same revision prove exact membership because snapshot indices are contiguous. At the first mismatch the desired occurrence must be later in the unfixed suffix. Pull its longest adjacent target run to the mismatch. The fixed prefix stays intact and grows by at least one. Each move exchanges adjacent slices without changing multiplicity. At most max(0, n − 1) moves suffice. No minimum claim. A separate tuple replay checks target equality, preservation and original keys before returning. Confirmation recomputes the canonical plan.

## Execution and recovery

One synchronous simulator per reviewed operation. confirm issues a single-use in-memory token for an exact validated proposal. Issuance requires identifiable observed keys in original order and the reviewed revision. Reconfirmation replaces the previous token. Drift before confirmation requires a new reviewed session. Execution independently checks freshness. Submitting another draft consumes it and fails. A future editor must invalidate consent even for edits reverted before submission. This API cannot observe unsent edits.

Execution checks cancellation and compares full order and revision before each move. It computes the next expected sequence on demand, applies one positional operation and compares observed order, returned revision and simulated change count. A race can still apply a move before detection. The result holds the last verified state and count, plus a pending expected order when relevant. Cancellation is cooperative at step boundaries. Blocked, cancelled, conflicting and uncertain sessions require reconciliation and new confirmation. Completion closes the session even for a no-op. A new operation requires a fresh reviewed snapshot and simulator.

Reconciliation starts by observing. Unchanged verified state means no further move applied. A matching next order with exactly one new change attributed to this writer proves application in this model. Other identifiable changes diverge, including an external edit that happens to produce the same order. Lost occurrence attribution (identifiable set false) yields unknown and keeps the gate closed. Re-keying the observed items for review changes session labels only. It never rewrites the playlist. No automatic continuation or rollback.

**Assumptions and risks.** Synthetic serial numbers, writer attribution and surviving duplicate labels are privileged simulator evidence. A remote revision alone cannot establish these facts or provide atomic compare-and-swap. Without evidence, remain uncertain. The simulator models reorder and revision drift, not arbitrary external additions or deletions. It has no cross-process lock, crash persistence or recovery after process loss. Interrupt tests cover in-memory interruption. The package trusts local Python callers and its simulator hooks.

## Independent review and corrections

The reviewer reported 33 passing tests on Linux CPython 3.13.5, matching move counts, and reproduced a lost stop after a callback exception, stale confirmation, and an over-budget invocation. Further findings covered sparse local tags, overly broad movement blocks, reused revision IDs and greedy move counts. The contracts above incorporate the corrections.

Unexpected ordinary exceptions now record a stopped result before propagating. FAILED means the next write had not begun. UNCERTAIN covers an exception during application or verification. The checkpoint retains verified count, last state, expected order when computed, and exception class only. Explicit simulated refusals return BLOCKED. Callers must avoid logging raw exceptions or playlist state. Reconciliation is mandatory after all stops. A revision label collision now uses a suffix without advancing the change counter twice. Process termination, interpreter crashes, power loss and resource exhaustion that prevents checkpoint creation cannot be recovered in memory.

For target (2, 1, 4, 3, 0) the greedy baseline takes four moves. From ascending order, moves (0, 2, 4) then (1, 2, 5) reach it in two. The regression checks both paths. Exact small-instance comparisons and heuristic research are deferred to [Phase 4](../FEATURE_BACKLOG.md).

## Measured evidence

CPython 3.12.16, Windows 11 build 26100, Intel64 family 6 model 94 stepping 3, four logical CPUs visible. The Windows alias failed and the launcher found no registered interpreter. Used an available bundled interpreter directly. No dependencies installed. The standard launcher setup and wheel build were not exercised.

`python -B -m unittest -v` equivalent with that executable originally passed 33 tests in 0.547 s, including all six unchanged Phase 0 cases. The 27 new methods include all 874 targets for sizes 0 through 6, independent list replay and gap examples, fixed-seed shuffle, duplicate locals and tracks, mixed preview and malformed rows, cursor and retry boundaries, snapshot immutability, confirmation, drift, cancellation, interrupts, ambiguous copies and all nine injected writer faults. Size tests cover ingestion, planning and execution through 10,000 slots.

After corrections all 43 tests passed in 0.802 s on the Windows runtime above. Ten added methods cover failure checkpoints before, between and after writes, stale and superseded tokens, revision collision, sparse metadata, content identity, retry timing, protected intervals and the greedy counterexample. The original blank local title rejection case now tests a boolean title instead.

Post-correction single run of `benchmark.py` with perf_counter in seconds. Each size uses repeated identical tracks and a fresh Random(42) shuffle of occurrence keys. Excludes fixture construction, target shuffle and writer initialization. Confirmation includes replanning. Execution includes verification.

| Slots | Ingest | Plan | Moves | Confirm | Execute |
|---:|---:|---:|---:|---:|---:|
| 0 | 0.000216 | 0.000014 | 0 | 0.000019 | 0.000013 |
| 1 | 0.000251 | 0.000053 | 0 | 0.000021 | 0.000010 |
| 100 | 0.003151 | 0.000986 | 90 | 0.001124 | 0.001261 |
| 101 | 0.002668 | 0.001087 | 93 | 0.000938 | 0.001180 |
| 1,000 | 0.030806 | 0.030786 | 987 | 0.030406 | 0.045021 |
| 10,000 | 0.235326 | 2.467572 | 9,983 | 2.336305 | 3.534818 |

All move counts matched the original run. With digest validation, 10,000-slot ingestion increased from 0.146054 s to 0.235326 s. Single runs cannot isolate timing effects. Ingestion scales with payload size. Planning and confirmation can each cost quadratic time due to linear searches and slicing. Simulation costs O(n × moves + n). Peak working space is linear in input size and plan length because only current and adjacent states are needed. Peak bytes were not measured. Nearly one move per shuffled slot is expensive even offline. These measurements establish no remote feasibility or latency.

## Inventory and independent review

- [Domain](../../backend/domain.py) and [planning tests](../../test_planning.py) cover identity, permutations and ranges. Review revision uniqueness and prefix proof.
- [Ingestion](../../backend/application/ingestion.py) and [reader tests](../../test_ingestion.py) cover schemas, pagination and retry limits. Review local validation and total completeness assumptions.
- [Execution](../../backend/application/execution.py) and [failure tests](../../test_execution.py) deserve first review, especially one-use consent, serial evidence, races and ambiguous recovery.
- [Benchmark](../../benchmark.py), [packaging](../../pyproject.toml), backend and application package initializers, README, AGENTS, [architecture](../ARCHITECTURE.md), [product rules](../PRODUCT_SPEC.md), [backlog](../FEATURE_BACKLOG.md) and this report complete the changes. Phase 0 code and tests remain untouched.

## Gate

Track B remains disabled pending [authoritative policy answers](../FEASIBILITY.md) on analysis, matching, processing and retention, followed by applicable integration and separate disposable write-test approval. No live guarantees have been verified. Proposed Phase 2 after independent acceptance and explicit authorization covers a rights ledger, predeclared thresholds and an independently labeled identity and genre pilot with precision, coverage, abstention and homonym challenges. No Phase 2 work started.
