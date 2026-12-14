# Proposed architecture

## ADR 001 · local modular monolith · proposed

One loopback process with a same-origin responsive browser UI and a pure Python domain package. No distributed queues, cloud dependency or client-held Spotify secrets. This minimizes private data movement and makes simulation reproducible. Cost is local setup and explicit recovery after shutdown. Keep a synthetic demo build independent of authorization. No runtime stack installed in Phase 0.

Phase 1 implements the pure domain in `backend/domain.py` and in-memory synthetic services in `backend/application/`. The [offline contract](phases/PHASE_01.md) uses standard-library validation and full immutable draft equality for confirmation. The remaining boundaries are introduced only when used.

[Phase 2C](phases/PHASE_02C.md) adds a pure genre package. Its application bridge consumes the [Phase 2B report](phases/PHASE_02B.md) and supplied evidence in memory. It preserves the decision and key for each occurrence, shares classification by effective subject and leaves ordering untouched. [The revised classifier](phases/PHASE_02C.md#correction-pass--2c-2) separates provenance, eligible witnesses and reviewed display anchors. Membership indexing is limited to provably separable reports. The optimization design below remains proposed.

- backend/domain accepts immutable occurrences, resolved evidence, constraints and settings. Returns blocks, ordering, cost components, explanations or typed conflicts. No HTTP, database, Spotify identifiers as grouping logic, framework types or hidden I/O.
- backend/application owns import, validation, immutable baseline, recommendation, draft commands, confirmation and reconciliation. Ports separate source reader, independent evidence resolver, state store and optional positional writer. Provide only synthetic implementations initially. No path from Spotify to a resolver without clearance.
- backend/adapters validates untrusted input with Pydantic at FastAPI boundaries. Enforce loopback host/origin, session and CSRF checks. Disable request body and callback logging. Expose opaque local occurrence keys. Never accept arbitrary continuation URLs or send bearer tokens across origins.
- frontend uses React and TypeScript with Vite. Derive visible rows from normalized tree and stable keys. Evaluate dnd-kit keyboard, pointer and touch behavior with virtualization before adoption. Keep non-drag controls. Tailwind and selected shadcn/ui components only after accessibility and license review. Browser submits semantic commands with expected draft revision. Server validates, records inverse and invalidates confirmation.
- fixtures and benchmarks hold only synthetic or separately cleared inputs and reproducible manifests. scripts host deliberate diagnostics. docs records decisions. No placeholder services.

Flow is read → check complete revision → resolve permitted evidence → partition → propose → validate permutation → edit → review. Optional execution is a separate capability. Bind confirmation to an immutable revision and draft digest. Simulate range moves first. Serialize per playlist, verify current sequence before each move, compare returned snapshot and re-read expected intermediate state. Stop on divergence, unknown outcome or insufficient quota. Recovery starts from observed state and fresh consent. A server merge can still race any check. If that residual risk is unacceptable stay preview-only.

## ADR 002 · memory first · proposed

Keep five distinct session artifacts. The immutable baseline identifies each original slot. The recommendation is a reproducible reset target. The editable draft carries undo/redo. Explicit confirmation freezes one validated order and its source revision. Temporary execution state holds only permitted expected positions, last verified step and unresolved outcomes. Invalidate confirmation on drift or editing. Stop on uncertainty and purge operational data on reconciliation or expiry. Disable execution if the permitted lifetime cannot support safe interruption handling.

Later use SQLite for permitted preferences, scoped corrections, categories, templates and explicitly saved arrangements or unfinished drafts. These preserve user work, never a rolling archive of applied playlists. Delegate historical restoration to native History where available. A [last-success marker](FEASIBILITY.md) is conditional. Require purpose, minimal fields, isolation, expiry and purge tests for all linked state. Keep tokens out of SQLite. Consider SQLAlchemy and Alembic as schemas evolve and PostgreSQL only for demonstrated deployment needs.

## Optimization design

For m movable blocks let p_i be a normalized nonnegative evidence vector over reviewed genre nodes. Roll up to a chosen granularity without double counting shared ancestors. Let D be capped shortest-path distance on a versioned undirected graph with nonnegative edge lengths, normalized to [0,1], disconnected pairs at 1. Consider optimal transport between p_i and p_j with ground cost D as a small-instance reference. This respects mass shared across styles. Compare cheap weighted Jaccard on ancestor-expanded vectors before paying transport cost. Unknown blocks are outside the style objective.

Minimize over feasible open paths π

    α Σ d(π_i,π_{i+1}) / max(1,m−1)
    + β Σ_g max(0,runs_g−1) / max(1,m)
    + γ inversions_of_surviving_occurrences / max(1,choose(survivors,2))
    + δ distance_from_requested_start

Weights nonnegative. Runs use dominant display genre. No return edge. Disable missing start term. Score within populations, include fixed boundary neighbors for local repairs. Full mode emphasizes transitions, maintenance raises γ. Hard constraints define feasibility, never finite penalties. Block contraction makes default continuity structural. Pure additive path costs permit subset dynamic programming on small cases. For full objective use exhaustive feasible permutations up to eight blocks as an oracle. Ordinary TSP solvers do not automatically account for runs and inversions. Phases 2–4 must validate independent genre labels, calibrate weights, test normalization across sizes, compare movement metrics and specify numerical tolerances and deterministic tie handling. Transport, extra heuristics and solver packages are experiments only.

Compare input, seeded shuffled blocks, alphabetical artist, categorical style, nearest neighbor and feasible 2-opt with full rescoring. Compare hierarchical clustering with leaf ordering for section stability. Reject reversals breaking locks or internal order. For insertion between u and v start with d(u,x)+d(x,v)−d(u,v), omit missing endpoints and recompute other penalties. Pair tables cost quadratic memory. Profile sparse candidates before dense matrices at scale. Use NumPy/SciPy for measured numeric needs, NetworkX for graph prototypes, OR-Tools only if constraints justify modeling overhead. Defer annealing until simpler baselines plateau.

Evaluate classification separately per [metadata plan](METADATA.md). For ordering report conservation and split failures first, then independent held-out style boundaries, blinded pair preferences, displacement, run counts, simulated moves, wall time and peak memory. Stratify by duplicates, uncertainty, mixed styles, locks and size. Report paired changes across fixed seeds, uncertainty intervals and oracle gaps. Never use optimizer cost alone as evidence of musical quality. No Spotify benchmarking.

Use unittest now, later pytest with invariant generation, Ruff and mypy. Vitest for command history, ESLint and TypeScript for UI, Playwright for keyboard, mobile and error journeys. GitHub Actions only on public synthetic fixtures within free limits, no secrets. Docker only if setup reproducibility warrants it.
