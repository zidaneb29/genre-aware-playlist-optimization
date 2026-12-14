# Delivery gates

Each phase depends on the preceding accepted artifacts. Offline work may continue independently of Spotify clearance. See the linked phase reports for measured results.

| Phase | Work and dependencies | Exit test and open decision |
|---|---|---|
| 0 · foundation | Inspect repository, evidence, contracts and probes | Offline suite passes, risks and unknowns recorded. Review product defaults. |
| 1 · ingestion and execution simulation | Synthetic reader, immutable snapshots, occurrence validator, range simulator and conflict states | Test empty, 1, 100, 101 and 10,000 slots. Exact multiplicity, zero silent losses, stop on every injected drift, missing page, timeout and quota exhaustion. Exhaustively replay all target permutations through six slots. Meet all validation gates below. |
| 2A · [feasibility](phases/PHASE_02A.md) | Field rights, bounded public smoke test, evaluation design | [Final experiment](phases/02A_FINAL.md) accepted. Offline-only 2B subsequently authorized. |
| 2B · [metadata engineering](phases/PHASE_02B.md) | Offline retrieval, normalization and identity verification | Complete and accepted for publication. Synthetic results only. General discovery still needs a cleared catalog. |
| 2C · [genre engineering](phases/PHASE_02C.md) | Offline taxonomy, attribution, classification and reference preparation | 2C.1 accepted as offline engineering. 2C.2 remains open pending adjudicated references, reviewed source independence, disjoint splits and frozen thresholds. Phase 3 has not begun. |
| 3 · core | Contracted artist blocks and deterministic baseline | Exact permutation and zero unauthorized splits on every fixture. Identical repeated output and explicit conflicts on infeasible inputs. Test duplicate vs distinct versions, unresolved identity, both population orders, local integration, granularity and reversal invariants. |
| 4 · evaluation | Frozen corpora, baselines and oracle | Report paired results on at least three size bands and oracle comparisons through eight blocks. Select simplest method supported by independent judgments. |
| 5 · editor | Validated commands and responsive hierarchy | Keyboard and touch tests for custom section creation, group moves, correction, undo, reset and comparison. Every edit invalidates prior confirmation. Decide drag library after prototype. |
| 6 · state | Field-by-field privacy review and local storage | Two synthetic accounts cannot read each other's drafts. Restart, migration and purge tests pass. Verify saved user work survives restart without retaining completed operations. Decide permitted lifetimes. |
| 7 · maintenance | Current selection, date evidence or inferred runs, locks, selected scope | Test all four workflows, distinct-recording transitions, missing times, cutoff ties and ambiguous copies. Zero lock violations. Report survivor inversions. Review preservation controls. |
| 8 · reliability | Integrated offline app | Test 10,000-slot navigation, interrupted sessions, keyboard-only and mobile workflows. Record performance against predeclared hardware budgets and close all critical security/accessibility defects. |
| 9 · release | Reviewed licenses, evaluation and documentation | Clean checkout reproduces tests and demo without credentials or paid services. Verify no Spotify network calls in demo. Obtain publication approval. |

## Phase 1 acceptance checklist · offline only

Independent review found five limitations in the temporary probe. Keep that code unchanged. A production-quality synthetic reader and simulator must pass these additional tests alongside the size and permutation targets above.

- Reject boolean offsets and range indices even though Python treats booleans as integers. Validate field types, bounds, wrapper and nested payloads at runtime. A local flag alone cannot validate malformed data. Distinguish malformed, unsupported and unavailable slots. Block unsafe plans without losing positions.
- Replace preassembled pages with a synthetic reader that verifies requested continuation, advancing offsets, stable revision, total and terminal completeness. Inject repeated, skipped, overlapping and truncated pages. Never accept a partial snapshot.
- Freeze complete snapshots and assign unique occurrence keys even for identical duplicates. Validate the exact occurrence permutation before planning positional moves. Replay each plan and assert the exact target sequence and unchanged input.
- Reject excessive Retry-After values. Declare maximum delay, attempts and total elapsed budget. Test below, at and above each bound. Stop rather than shortening a server delay or retrying exhausted quotas.
- Inject drift before and between simulated moves, timeout both before and after simulated application, interrupt and cancel mid-plan. Stop further moves, reconcile against observed state and require fresh confirmation when uncertain. No destructive reset or blind retry.

## Scope boundary

Start with synthetic schemas, paged reader contract, source revision plus occurrence keys, permutation checks, simulated move plan and failure injection. Require review of [Phase 0](phases/PHASE_00.md) first. No UI, genre engine, durable account data or remote writer. A future local read diagnostic requires verified governing agreement, approved data use, confirmed owner and callback, sanitized output and a user-operated browser flow. Separately approved disposable write tests must demonstrate actual local support and recovery before any production plan. Failure keeps execution disabled.
