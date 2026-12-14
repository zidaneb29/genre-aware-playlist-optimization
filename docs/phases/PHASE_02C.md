# Phase 2C · Offline genre classification

**Phase 2C.1 is accepted as offline engineering and approved for publication. Phase 2C.2 remains open.** The starting checkout was clean at `ae2e68e2616feab3bb5ee23e8b98b41dd1ed5b32` with 110 passing tests. Acceptance covers the offline implementation and reference preparation. Phase 3 has not begun. No sequencing, similarity, artist blocks, UI or permanent storage were added. [Track B](../FEASIBILITY.md) remains blocked. Live MusicBrainz access remains stopped pending clarification.

## Review inventory and reproduction

### Final independent verification

The user supplied the following execution record from an isolated Linux CPython 3.13.5 reconstruction using the uploaded closeout files and previously supplied Phase 2B dependencies. The [prior-art audit](../PRIOR_ART_AUDIT.md) preserves earlier source-review findings.

```sh
python -B -m unittest test_genre test_genre_application test_genre_corrections
python -B -c 'from genre_comparison import comparisons; comparisons()'
python -B genre_review.py
python -B genre_eval.py
```

All 51 genre tests passed in 0.068 s. All 21 policy configurations completed, reproducing original synthetic coverage of 5/10, 5/10 and 6/10. Reference preparation retained 180 unresolved slots, five artists per split in each stratum and the John Williams cross-split flag. The genre benchmark passed its occurrence-preservation and decision-reuse assertions. Bridge times were 0.00606, 0.01503 and 0.08483 s for 100, 1,000 and 10,000 occurrences respectively. Peak traced bridge memory at 10,000 occurrences was 1,041,280 bytes.

The independent reconstruction did not include the exact 161-test checkout or its 50-file manifest. The complete dense-certificate and distinct-artist benchmarks were not independently rerun. Those results below are local. Musical accuracy and calibration remain open under Phase 2C.2.

## Focused closeout

### Permission and correction contract

* The caller may disclose the subject, tier and denial status as control information. Denied labels, annotation vetoes, family assignments and other restricted content cannot contribute. The result records a redacted disposition. Diagnostic copies of family-review exceptions include only annotations in the permitted packet. The caller retains the original evidence and certificates.
* A permitted observation can carry an explicit review veto. A separately authorized safety or identity judgment can also travel as a subject-bound `ReviewVeto` with reviewer and reason on the application packet or classification call. Supply only independently cleared review text. A veto blocks automatic fallback and a supported manual assignment until resolved. Unverified identity still abstains. A veto embedded only in denied contents has no authority.
* At a tier with a denial, an eligible answer from permitted observations explicitly assigned to that tier may stand. Otherwise stop with RIGHTS. Earlier eligible answers stand. Without a denial, insufficient career samples may still support a labeled partial proxy. With a PARTIAL denial, a failed STYLE assertion alone cannot supply that answer. Permitted explicit PARTIAL evidence must qualify on its own.
* A manual genre after RIGHTS is a separate, independently authorized session assertion. Its reviewer and reason document the basis. The caller is responsible for that authorization. No provider permission changes, no withheld row becomes visible, and no restricted evidence enters the manual explanation. Removing the edit restores the original RIGHTS decision. The manual answer remains outside automatic comparisons.

### Bounded witness interpretation

The provisional default remains ORDINAL. In WITNESSES, `fine_minimum` sets the fine-answer threshold. Ranking checks compatible sets through `min(8, max(3, fine_minimum))` subject to the search budget. With the usual minimum of two, four mutually compatible witnesses versus three yields a three-versus-three tie. Both meet the threshold. The explanation reports certified sets within the ranking limit, with separate diagnostics for unresolved fine sufficiency and incomplete ranking on budget exhaustion. No exact maximum or unbounded clique search is implied.

### Local closeout record

Windows 11 AMD64, CPython 3.12.16, MSC v.1944. PowerShell used the existing interpreter in `$py` with bytecode disabled.

```powershell
& $py -B -m unittest test_genre_corrections test_genre test_genre_application
& $py -B -m unittest -v
& $py -B benchmark.py
& $py -B metadata_eval.py
& $py -B genre_eval.py
& $py -B genre_review.py
& $py -B genre_comparison.py
git diff --check
```

**161 local tests passed in 1.879 s**, comprising 110 original tests and 51 genre tests. Phase 1 moves stayed at 0, 0, 90, 93, 987 and 9,983. Phase 2B returned 19 targets, 24 comparisons, 14 retrieved truths, six correct accepts, zero incorrect accepts and 13 abstentions. All 21 policy comparisons ran. The three original baselines answered 5, 5 and 6 of ten. Reference preparation retained 180 unresolved slots and the John Williams flag. The frozen input digests match the correction record below. Final 50-file Python manifest SHA-256 was `2d7b56d3c9d6dadfaeb2ffe157a6ecee17a112b400c6ad06ac8586d8c21c90e5`.

Repeated-artist bridge times were 0.01687, 0.04324 and 0.17371 s for 100, 1,000 and 10,000 occurrences. Peak traced memory at 10,000 was 1,058,512 bytes. The dense 1,000-event case checked 499,500 certificates in 4.69703 s with 80,534,098 peak traced bytes. At 10,000 distinct artists indexing took 0.23385 s and the full genre bridge took 1.82397 s with 18,386,504 peak traced bytes. Both 10,000-occurrence workloads preserved every key. These are local synthetic measurements.

## Earlier implementation and correction records

Run these commands at the checkout root on CPython 3.12. No installation, credentials, private data or network needed.

```text
python -B -m unittest -v
python -B benchmark.py
python -B metadata_eval.py
python -B genre_eval.py
python -B genre_review.py
git diff --check
```

* Review [taxonomy](../../backend/genre/taxonomy.py) and [mapping](../../backend/genre/mapping.py) against the unchanged [synthetic graph](../../research/graph.json). The [package](../../backend/genre/__init__.py) has no initialization side effects.
* Check [attributions](../../backend/genre/evidence.py) against [Phase 2B relations](../../backend/metadata/evidence.py). Inspect the transitive treatment of uncertainty and the scope of the review records.
* Inspect [classification and corrections](../../backend/genre/classify.py) and the [application bridge](../../backend/application/genre.py) against [Report.assess](../../backend/application/metadata.py). Verify the lower bound, completeness, effective identities, tiers and preservation of all occurrence keys.
* Inspect [evaluation](../../backend/genre/evaluation.py), [reference preparation](../../genre_review.py), [authored challenges and benchmark](../../genre_eval.py), [domain tests](../../test_genre.py) and [application and metric tests](../../test_genre_application.py) for denominators, applicability assertions, leakage and performance limits.

## Representation and source boundaries

The pure Python domain accepts frozen values. A Genre key has its own type, separate from an entity or occurrence. Each concept has a display term with optional language. Each concept, typed edge and mapping rule carries source, revision, license and review information. Callers own the underlying review and must issue new versions on change. Version strings do not authenticate content. Only the six authored concepts enter the demonstration. No outside taxonomy was imported.

Child-to-parent subgenre edges form a DAG. Immutable sorted parent and child indexes support deterministic iterative closure, hierarchy components and parent-first graphlib ordering. Duplicate keys and edges, dangling endpoints, self edges, incomplete fusion sets and hierarchy cycles fail. Multiple parents and disconnected roots are valid. Fusion has at least two inputs. Directional influences and fusion assertions have no effect on hierarchy, equivalence or scoring. An ancestor reached through a diamond appears once.

Vocabulary rules require provider, dataset revision, full path, language and terminology context. Compare NFC case-folded text after collapsing whitespace within each segment. Keep accents, scripts and punctuation. Only an explicit rule maps a canonical spelling or synonym. A reviewed override replaces one existing normalized key. Duplicate, orphan, stale and dangling rules fail. A rule can return several candidates or a separate descriptor category. Ambiguous, invalid, excluded and unmatched text never creates a node. Geography alone, mood, era, language and production tags remain outside the genre set. Apply the same exclusion mechanism to instruments and commercial categories. A reviewed regional style can be its own concept in its original language.

The original Annotation and Origin stay attached, including the raw triple-hyphen path, source version, row and column, timestamps, restriction, subject and group context. The term path asserts no canonical edges or ordering preference. The fixture demonstrates a provider-specific interpretation of “step”. No automatic fuzzy match, transliteration or leaf-only fallback.

### Rights decisions inherited from Phase 2A

Follow the [field ledger](02A_RIGHTS.md), [source investigation](02A_SOURCES.md) and [accepted research scope](02A_FINAL.md). The MIT project license applies to authored code and fixtures. A source record alone grants no permission.

| Resource | Decision for later work |
|---|---|
| MusicBrainz vocabulary, aliases and typed relationships | Confirm exact core tables, revision, rights and acquisition permission. Keep derived tags and votes separate. Resolve the MetaBrainz question before any resumed access. |
| Wikidata concepts and subclass claims | Structured facts were identified as CC0. Review ranks, references, entity types and semantics individually. Additional acquisition needs authorization. |
| Historical Lastfm and Tagtraum paths | Different historical tagging processes, potential shared imports. AcousticBrainz Genre Dataset, Bogdanov, Porter, Schreiber, Urbano and Oramas, ISMIR 2019, Zenodo v1, CC BY-NC-SA 4.0. Private noncommercial research boundary. No historical rows or derived mapping tables included. Synthetic decoder tests only. |
| Soundlore, MetaBrainz genre-matching, Open Music Taxonomy, FMA and LCGFT | Check upstream fields separately from code licenses. Soundlore has mixed sources. No assumed grant for matching tables or LCGFT. Review JSON versus prose and FMA attribution before any acquisition or reuse. |

## Correction pass · 2c-2

**Provisional default.** Use hierarchical projections, ordinal support capped at a reviewed pair and guarded first-eligible fallback. [The prior-art audit, Section 1](../PRIOR_ART_AUDIT.md#1-classification-before-optimization) motivated this change. The original policy and measurements below remain historical comparison evidence. No probability calibration or production genre coverage follows.

### Local evidence before editing

The base was `ae2e68e2616feab3bb5ee23e8b98b41dd1ed5b32` plus the uncommitted 2C and research work. The initial rerun passed 140 tests in 1.634 s. Phase 1 move counts and the Phase 2B challenge counts matched the historical local figures below. The ten unchanged cases again yielded 5, 5 and 6 answers. The repeated 10,000-slot bridge took 1.57295 s and 882,856 peak traced bytes. Classifying 10,000 shared-event annotations took 0.23437 s. A separate bridge probe with one recording per artist took 0.03853 s for 100 and 0.77584 s for 500. These single runs motivated checking a restricted fast path.

Pre-edit LF-normalized SHA-256 values for the main comparison files follow.

```text
f8a176ae3dffadb1e298a0440e92e12b3732aaa68d1f161bb763a429c5bb4b8e  backend/genre/classify.py
2a4ec7d2b074c8b628ca415205ed79ade15290f6eeb2e46e44295daee74f76a6  backend/genre/evidence.py
40f4c0b6704b8bd5167c31508cd83c79b27c7495dfebbc4be84e3dbbf7f9f3ba  backend/genre/evaluation.py
45c49a2acf709364ebbf48193ede401feba081f4dbe70502aec92e93b9af57ba  genre_eval.py
```

The audit probe reproduced locally before editing. A reviewed ink and chalk pair mapped to c. Appending unmapped reed, coastal, a lower artist proxy or a third unreviewed weave separately changed the hierarchical answer to a and b with no fine label. A direct uncorroborated weave plus historical Lattice left PRIORITY and UNITS unanswered. HIERARCHY retained a and b. These failures are reproducible with `Policy.baseline(method)`, which retains 2c-1 unit construction and strict selection inside the shared classifier for the original authored vocabulary.

### What counts as support

* [Provenance](../../backend/genre/provenance.py) indexes permitted annotations, including context, before tier scoring. Identical observations share an event index. Source-scoped event IDs and verified common lineage connect retrievals. Directional upstream assertions propagate roots without joining co-parents. Missing upstream inputs and cycles fail closed. Root and family overlaps, conflicting assignments and review references remain inspectable via the ledger, original permitted rows, derivations and certificates. Restricted observations remain with the caller. The explanation records their disposition without exposing their raw annotation. A restricted bridge supplies no lineage fact.
* The distinction between derivation and attribution follows the PROV-O discussion in the audit. Copying research motivated explicit family constraints. No copying probability is estimated. A family name alone never grants independence. Pair reviews bind exact observations and review revision. Optional FamilyReview records bind both source families, dataset versions, channels, entity fields, annotation dates, review period, expiry, exceptions, reviewer, rationale and citations. The caller supplies an explicit as-of date. Unknown annotation dates cannot qualify. Only reviewed verified origins can participate. Exceptions also exclude downstream use of that root. Review records are assertions requiring human substantiation. All demonstrations use authored synthetic contracts.
* The ledger checks certificates against actual dependencies, even those established by a permitted unscored row. Contradictions remove the disputed edge and flag the certificate and root or family. Uncertain or unreviewed relationships create no edge. Repeated subjects and release groups limit career contributions separately from source independence. Diverse releases or periods can establish sample breadth only. They cannot independently verify career representativeness.
* Within each eligible label the ordinal method records absence, one observation or a reproducible compatible pair. Witness IDs index the ledger's ordered annotations. The alternative WITNESSES method also checks mutually certified triples and higher configured thresholds, up to eight witnesses and a default budget of 4,096 combinations per label beyond pair verification. Budget exhaustion records unresolved sufficiency. A certified lower bound can still support a coarser answer. No exact maximum is claimed. The tests compare triple sufficiency with exhaustive enumeration on all 64 four-event review graphs.
* [Projection](../../backend/genre/projection.py) binds reviewed broad, intermediate and fine anchors to a taxonomy revision. The unchanged six-node fixture explicitly uses broad a, b, e and fine c, d, f with no intermediate anchors. A separate irregular graph exercises the missing and intermediate cases. Parent-first propagation preserves nearest anchors per branch, prunes redundant shortcut ancestors, deduplicates diamonds and records gaps. Isolated fine anchors need no broad assignment. Queries never descend. Validation rejects dangling, overlapping or inverted anchors. Results retain the policy, corrections and references check the same projection revision, and evaluation checks the full policy projection. Callers must issue new versions on change.
* Following the beets staging and OpenNoise crosswalk lessons, first resolve mapping, eligibility and support within a tier. An eligible direct broad result or tie stops fallback. STRICT stops at the first qualifying mapped tier even if precision fails. FIRST continues after insufficient support. GUARDED additionally requires each proposed lower-tier answer to share a reviewed broad branch with each earlier failed mapped tier. No known overlap means review. Identity failures, explicit vetoes and a denied tier with no eligible answer block further inference. Attempt records preserve candidates, support and rejection reasons. Partial careers retain their own level and incomplete status.

### Comparative findings

[genre_comparison.py](../../genre_comparison.py) runs 21 configurations against the same ten authored cases and a separate 13-case correction panel. [Focused tests](../../test_genre_corrections.py) also cover permutations, permissions, actual dependencies, projection gaps, scoped reviews and membership uncertainty. The original panel retained its per-method coverage and broad and fine top counts across all configurations. See the original table below. It cannot discriminate among the revised policies.

| Separate challenge | Original | Revised |
|---|---|---|
| Reviewed pair plus each of eight extra observations | Only denied and context additions retained c | All eight retain c, including the unknown third source |
| Permitted unscored row proves shared origin | No fine answer | No fine answer and an explicit certificate conflict |
| Uncorroborated direct c, compatible historical a | Two non-hierarchical methods abstained | FIRST and GUARDED recover a in those methods |
| Same direct c, historical e | Two non-hierarchical methods abstained | FIRST chooses e, GUARDED withholds it. Hierarchical methods retain direct a and b in both probes |
| Three reviewed sources for a versus two for e | Unit and hierarchy methods select a | Ordinal keeps a and e tied. Bounded witnesses select a. Priority stays tied |

For the two fallback probes, strict non-hierarchical selection used history 0/2 times, FIRST 2/2 with one incompatible branch, GUARDED 1/2 with no incompatible choice. Hierarchical selection used history 0/2. Ordinal avoids treating a third reviewed source as established predominance without calibration. Guarded selection avoids the observed incompatible fallback. These are engineering decisions based on authored counterexamples only.

Five earlier assertions changed deliberately. A third unknown observation no longer erases c. Context can establish provenance while denied rows are redacted. Reissues remain distinct observations subject to a common cap. Unreviewed disagreement is unknown and counted per projected cut. The original diamond test now explicitly declares its sole broad ancestor. The graph and original challenge population are unchanged.

Evaluation compares source sets at equal subject, field and projected cut only with positive independence for every cross-pair. Shared, possible and unknown exclusions have separate counts. Marginal corroboration requires nested inputs and reviews, the same policy and vocabulary, and the same tier when the baseline has one. A gain requires a newly corroborated label. Existing-label gains and additions to the label set are separate and can overlap. Legacy unit comparisons do not qualify for witness gains. Projection availability uses selected concepts, while missing judgments and abstentions use common eligible entities. Manual answers stay outside baseline scoring.

### Local verification · 14 December 2026

Windows 11 AMD64, bundled CPython 3.12.16, MSC v.1944. The following PowerShell commands used the existing interpreter path in `$py`. No environment creation or installation. The same first five commands ran before editing. The comparison harness was added afterward.

```powershell
& $py -B -m unittest -v
& $py -B benchmark.py
& $py -B metadata_eval.py
& $py -B genre_eval.py
& $py -B genre_review.py
& $py -B genre_comparison.py
git diff --check
```

157 tests passed in 1.840 s, comprising the original 110, 30 earlier genre tests and 17 correction methods. Phase 1 moves were 0, 0, 90, 93, 987 and 9,983. Phase 2B returned 19 targets, 24 comparisons, 14 retrieved truths, six correct accepts, zero incorrect accepts and 13 abstentions. Reference preparation retained 180 unresolved slots and the John Williams name flag. No external execution is asserted.

The comparison harness prints the SHA-256 of a sorted manifest of LF-normalized Python file digests and relative paths. The 50-file result and frozen input digests follow.

```text
0325ee9a040afff0463bfe4018273e733b712e4f4775a86735b62f21756bdee4  Python manifest
dbae17995336f97e0ab2d9c28931adde7849c003a4f7bd89522b4d09b142ae8b  smoke.csv
ae158fedb68785ac0bc940819c0aae8a0004b83c923ba1768291b30222a42508  expanded.csv
6806a324e31a126f103deae22c128c89ab2653121af39671a8e6b547398e4e3d  graph.json
0797d09bffe0adfb2b4c8a71d34941296891f1f2746dfd7701e2257e6fbd5000  final_crosswalk.csv
```

### Scaling and limitations

Each cell gives classification seconds / peak traced bytes. Wall time and tracemalloc use separate runs. Fixture and certificate construction are excluded. For n rows the last three columns check exactly 1, n−1 and n(n−1)/2 certificates. The first three check zero.

| Events | Duplicate | Shared origin | Distinct, zero | One | Sparse | Dense |
|---:|---:|---:|---:|---:|---:|---:|
|10|0.00056 / 9620|0.00108 / 11044|0.00103 / 25656|0.00113 / 25656|0.00131 / 26992|0.00113 / 31600|
|100|0.00325 / 53632|0.00332 / 65036|0.00479 / 234074|0.00472 / 234074|0.00448 / 254106|0.04105 / 1821546|
|1000|0.02232 / 446908|0.03257 / 532492|0.04218 / 2230838|0.03722 / 2230774|0.04591 / 2384618|4.48668 / 80534018|

At 1,000 events one proof formerly triggered 499,500 pair comparisons. The new ledger checks one certificate. Dense certification still visits 499,500 pairs. Sorting distinct events costs O(n log n). Large root closures and family expansions can be quadratic. Each projected label scans approved edges, and projection binding visits the graph per classification. On 10,000 shared-event annotations the new integration took 0.25543 s. A thousand recording and career calls took 0.21298 and 0.21061 s respectively. This additional work is visible relative to the initial implementation.

| Distinct artists | Original assessments s | Indexed assessments s | Full genre bridge s | Peak traced bytes |
|---:|---:|---:|---:|---:|
|100|0.03181|0.00175|0.01665|208888|
|500|0.75899|0.00997|0.08360|938056|
|1000|3.23540|0.02340|0.18410|1835952|
|10000|skipped|0.23878|1.78216|18306400|

The high-cardinality fixture supplies one distinct recording per artist and no genre packet. Indexed assessments matched the complete Report.assess output through 1,000 artists. At 10,000 the harness checked every key and singleton count without running the quadratic comparator. The repeated 50-artist fixture with supplied career evidence took 0.01356, 0.04830 and 0.17734 s at 100, 1,000 and 10,000 occurrences. Peak traced bytes were 165928, 251696 and 1058016. The index trades memory for fewer report scans.

The bridge partitions only when all links have an effective artist in one namespace and no conflicting candidate primary for an original recording. In that case every other artist is unconditionally skipped by the original membership logic. Each partition still calls Report.assess, including its recording namespace and unresolved-count checks. Any uncertainty outside that fast path restores the original full scan. No Phase 2B code changed. Measurements are synthetic single runs with different evidence workloads.

## Original decision policy · 2c-1 comparison only

**Assumptions.** Version 2c-1 uses ordinal rules. No calibrated probabilities, provider accuracy ranking or age decay. Observation time and annotation time are distinct. Missing freshness stays unknown. The caller must review applicability, identity, rights and source family before supplying evidence. Permission defaults to false. Cross-entity inheritance additionally requires explicit applicability and review. A compilation association alone is inadequate. Context-only annotations do not participate. A historical recording with a contextual release group supplies one recording assertion. No historical identifier becomes verified through tag presence.

1. Use effective Phase 2B links. The caller must supply verified namespaces to inspect. Never pass provisional IDs as verified. Direct classification also requires explicit identity certainty. An unverified subject abstains before mapping. The bridge retains each Link with original automatic decision, corrections and key. Protected entries retain their reason. Unknown membership and uncertain distinctness stay unresolved. Only a complete count of one gives a singleton. A lower bound of at least two within one namespace suffices for recurrence despite other gaps. A single ID in each of two namespaces proves neither. Reuse one decision per subject within the call.
2. For singletons use the first mapped tier among recording, historical recording, applicable release or group, then artist proxy. For recurring artists prefer reviewed whole-career evidence, then descriptions from at least two independent units, releases spanning distinct groups and periods, then reviewed representative recordings across groups. Require comparable namespaces for diversity. Retain period and group on each assertion. With insufficient breadth, combine available career inputs only as a partial proxy. Never infer representativeness from playlist membership. Only an explicitly complete, mapped whole-career packet can establish full career coverage. No automatic discography acquisition.
3. Preserve every observation. Collapse identical annotations, alternate retrievals of source events, shared lineage and possible family overlap into contribution units. In career samples also join repeated subjects and editions in one group. Only exact reviewed annotation pairs with verified distinct lineage, reviewer, distinct citations and rationale can escape the default dependency assumption. The caller must substantiate these records. Software cannot authenticate a citation or human independence. Synthetic proofs state fixture assumptions only. No real independence records were created.
4. Exclude restricted and context-only rows from lineage analysis. Join all remaining pairs lacking such evidence, including unknown lineage. Indirect links take precedence even over an isolated pair review. This conservative rule can suppress genuine support when a permitted lower-tier or unmapped row has uncertain lineage. In the legacy comparison a packet without reviews needs only a linear number of unions to obtain one unit. Partial review can require quadratic pair checks. Never count retrieval bundles, columns, multiple hierarchy paths or occurrences as votes. One unit can describe multiple labels, once per label. The explanation records original observations, mapping rules, unit membership, suppression, review records, propagated nodes, contributing unit IDs and reasons.
5. Compare three policies on the same preferred tier. Level only gives equal standing to every eligible label. Dependency aware counts distinct units per explicit label. Hierarchical also credits each ancestor once per unit. All three require two units by default for any non-root classification. This configurable safety floor is uncalibrated. Roots are the broad cut for this small graph. Non-roots are the fine cut. Real taxonomies need reviewed cuts. Highest support wins, with redundant ancestors removed only among tied leaders. Keep incomparable ties as mixed with no primary. A better supported broad label can win. Lower-ranked or withheld labels remain inspectable in the explanation.
6. Distinguish missing evidence, insufficient usable evidence, ambiguity, invalid labels needing review, restricted use and unresolved identity. The level records the attempted tier even when specificity rules prevent an answer. An explicit session correction may select an alternative, override a conflict, supply a missing classification or retain Unknown or review. It binds reviewer, reason, taxonomy and exact artist or recording ID. Keep automatic and effective results side by side. Remove the edit and reapply to the automatic result to undo. Reject stale, duplicate, unused, unverified and cross-scope corrections. No name propagation.

### Corrections during local review

The first implementation let a restricted or context-only row connect otherwise independent evidence. Those rows now retain an explanation without affecting the unions. Possible family names use strict normalized comparison. The bridge rejects an artist proxy that disagrees with the effective primary and withholds a singleton decision for conflicting recording owners. Evaluation now checks observed lineage identifiers alongside family and provider exclusions, rejects mixed policy or vocabulary revisions within a system and keeps manual results out of automatic comparisons. Three additional regression methods cover exclusion, proxy scope and evaluation contamination.

## Original local synthetic evidence · before correction pass

**Codex passed 140 tests locally, including all 110 existing tests and 30 new methods.** The [Phase 1](PHASE_01.md) simulation again produced 0, 0, 90, 93, 987 and 9,983 moves. [Phase 2B](PHASE_02B.md) reproduced 19 challenges, 24 comparisons, 14 retrieved truths, six correct accepts, no incorrect accepts and 13 abstentions. The new tests exercise graph failure paths, Unicode, provider overrides, historical decoder semantics, dependency chains, inherited and career evidence, corrections, population uncertainty and evaluation gates.

The ten authored recording challenges exercise the scoring machinery. Separate tests cover career and population behavior. These numbers measure agreement with synthetic expectations only. They cannot estimate musical accuracy or justify tuning.

| Method | Answered | Broad top | Broad answered-only | Broad micro F1 | Broad hierarchy Jaccard | Same outcome as level only |
|---|---:|---:|---:|---:|---:|---:|
| Level only | 5/10 | 2/10 | 2/2 | 14/21 | 7/14 | 10/10 |
| Dependency aware | 5/10 | 3/10 | 3/3 | 14/20 | 7/13 | 9/10 |
| Hierarchical | 6/10 | 3/10 | 3/3 | 18/22 | 9/13 | 8/10 |

Seven of ten distinct mapping keys mapped uniquely. One each was ambiguous, unknown and excluded. Three of six comparable independent source pairs disagreed completely. No fallback was used in this panel. Hierarchy recovered one of five baseline abstentions by retaining multiple broad roots. Mixed sets count toward coverage and multi-label metrics. Only a unique projected choice counts as a top answer. Across methods fine top agreement was 1/3, answered-only 1/1 and micro F1 2/4. Two authored fine targets remained unanswered.

### Single-run performance

Windows CPython 3.12.16, Intel64 family 6 model 94, wall seconds. Generated multi-parent graphs of 32 and 4,096 nodes took 0.00087 and 0.10922 s to build. A thousand uncached ancestor queries took 0.01585 and 0.08423 s respectively. Building 10,000 annotations with ten copies per event took 0.15552 s. Mapping and integration took 0.21500 s. One thousand single-row recording and whole-career calls took 0.05977 and 0.05746 s respectively.

| Slots | Phase 2B inspection s | Genre bridge s | Bridge peak traced bytes |
|---:|---:|---:|---:|
| 100 | 0.01343 | 0.02028 | 87,672 |
| 1,000 | 0.03541 | 0.15819 | 158,848 |
| 10,000 | 0.29743 | 1.66234 | 882,856 |

Repeated 100 identities across 50 artists. Excludes snapshot, catalog and evidence construction. Memory uses a separate tracemalloc pass. The bridge calls assess once per artist, each scanning the report. Many distinct artists may be substantially slower. Decisions and traversal reuse stay within a call. No cross-version cache. These are synthetic timings only.

NetworkX was absent in the tested interpreter. [Phase 2A](PHASE_02A.md) identified BSD-3 licensing. graphlib and sorted adjacency indexes suffice for cycle rejection, order, closure and components. A future isolated comparison could independently check these invariants, supply better cycle diagnostics and measure object overhead before adoption. No dependency installed. Defer RapidFuzz, embeddings, neural models and vector storage.

## 2C.2 · Reference preparation and remaining gates

The [smoke crosswalk](../../research/final_crosswalk.csv) still contains five Wikidata-provisional identities among 24 targets and zero independently confirmed identities. The [expanded manifest](../../research/expanded.csv) is unchanged. The preparation script checks its LF-normalized SHA-256, builds unresolved slots for 60 careers and 120 recordings, and counts five artists per split in each of six strata. No actual target was classified or scored.

**Pilot proposal.** Start with tuning rows 1, 13, 24, 34, 41 and 55, one artist in each stratum. Review two recordings and one career per artist. Include version, region, time span and credit challenges. First try two rows to time the form and check citation availability. Measure minutes per case, unresolved fraction, disagreements, independent source yield and reasons for revision before expanding. Keep failures in the denominator. Do not replace difficult cases.

* Give two independent identity reviewers the target key and original credit and version prompts. Record canonical artist and recording IDs, edition, performance, first credit, aliases, group, collaborators, citations and uncertainty in the identity review record. Preserve conflicting and unresolved entries. Require two genuinely distinct recordings to evaluate a career under the paired design.
* Review the two John Williams roles across splits before treating them as separate people. Check the smoke remix credit involving Kanye West against the expanded artist target. Check the SOPHIE remix credit, guest artists, performance aliases, medleys and shared release groups. These are screening leads. The name screen cannot discover hidden collaborations. Enter stable shared connection tokens on every related reference, including smoke exclusions in the review ledger. Audit connected sets before freezing. Quarantine overlaps or explicitly reassign whole components with a signed change record and stratum counts. Do not silently alter the original list.
* Two region- and era-informed genre reviewers work blind to systems and each other. Record individual acceptable broad and fine sets, independent criticism, career sampling across releases and periods, reviewer roles and upstream source families. Preserve disagreements and uncertainty. Have a third reviewer adjudicate with reasons. Keep individual worksheets separate and bind their citations and decision to Reference. No adjudication means no accuracy score. Missing depth means no denominator at that depth.
* Freeze verified identities, graph cuts and versions, mappings, family exclusions, permissible evidence, connected splits, thresholds and protocol after tuning. Obtain human approval before a single held-out review. The utility requires a protocol reference for held-out runs. Operators must enforce blindness and the one-time freeze. No signed protocol exists yet.
* Use [the pre-analysis design](02A_EVALUATION.md). Supply paired results for every key in the split. Keep separate intent counts for unavailable, invalid, skipped and restricted sources. Pass only successful retrieval panels for marginal analysis. Compare within kind, challenge and stratum as well as overall. The common population excludes identity and rights failures. Withhold accuracy for any reference sharing a declared tested family or observed provider across systems. Callers must resolve aliases and imports. Count distinct mapping keys including language and context. Compare disjoint and partially overlapping source sets for the same subject, level and depth, excluding shared units. Report coverage, fallback tiers, abstentions, pooled precision, recall, F1, macro F1 and pooled ancestor-closure Jaccard. Zero denominators return None. Stability compares status and selected labels to the first system. Marginal coverage and recovery use all common cases and baseline misses respectively. Use the corrected label-specific witness gains above on nested evidence panels with fixed policy and tier.

**Outstanding authorization.** If reviewers lack cleared material, limit a future request to human inspection of independently licensed liner credits, edition listings and independent criticism for the six pilot artists and twelve recordings. Record citations and permissible structured facts only. Separate rights review and acquisition approval are needed for a production vocabulary. No new requests were made. Keep calibration, full Phase 2C acceptance and all later work pending.
