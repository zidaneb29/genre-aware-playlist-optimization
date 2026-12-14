# Pre-analysis design for later review

The [final entry proposal](02A_FINAL.md) moves regional and version challenges to evaluation for offline engineering only. Earlier gates below remain historical.

[Expanded manifest](../../research/expanded.csv) is an authored target list, not ground truth. Six strata × ten primary artists × two recording slots. Five artists per stratum for tuning, five held out. Keep smoke cases outside both sets. Challenge flags overlap and reflect intent. The two John Williams targets are different people. Confirm this before retaining the split. No random draw or seed. Restrict held-out results to final review.

Before scoring, two reviewers independently verify artist, recording, version, first credit and edition using cleared discographies, liner credits and identifiers. Resolve alternate names, collaborators, shared recordings and release groups across splits. Move connected identities together or quarantine and document imbalance before freezing the signed manifest. No replacement based on coverage. Record unresolved versions, including live medleys and ambiguous studio dates. Freeze references, permissible sources, graph revision, broad and fine acceptable label sets, and uncertainty before running systems. Two genre reviewers familiar with the region and era should work blind to predictions, using independent criticism and documented career samples, with third-party adjudication and reasons. Exclude labels derived from the provider under test or its imports. Leave unresolved if independent evidence fails. All reference labels are currently unresolved.

Score each recording in isolation and each artist with both verified distinct recordings. Repeat one occurrence synthetically as an invariance check. Compare the same entities across providers and preserve an intent-to-test table. Publish counts, percentages, unresolved reference counts, transport failures, invalid schemas, rights exclusions and not-attempted counts by kind, stratum, challenge, split and source. Zero denominators are undefined.

|Metric|Numerator / denominator|
|---|---|
|Identity precision|Correct automatic links / automatic links with adjudicated truth. Report unjudged links separately.|
|Identity coverage and unresolved rate|Accepted links / all targets and targets without accepted links / all targets. Also report correct links / targets with known truth.|
|Direct and combined evidence|Verified targets with usable direct or any allowed evidence respectively / verified targets with valid rights-cleared responses at required levels. Also report observed yield / all planned targets. Separate label presence from reviewed usability.|
|Marginal coverage|Newly covered by supplement after baseline / common verified, successful, permitted population. Also report gains / baseline uncovered on that intersection. Separate retrieval gain from new independent lineage.|
|Fallback frequency|Targets using each highest selected evidence level / verified evaluable targets including Unknown. Show manual overrides separately.|
|Broad and fine accuracy|Top choice in accepted set at that depth / targets with adjudicated labels at that depth, counting abstentions as misses. Also report answered-only accuracy.|
|Multi-label|On adjudicated sets at fixed depth pool entity-label pairs. Precision TP/(TP+FP), recall TP/(TP+FN), F1 2TP/(2TP+FP+FN). Empty predictions miss reference positives. Also average per-label F1 over reference-supported labels.|
|Disagreement|Disjoint mapped sets / paired independent nonempty mapped sets at equal level and depth. Exclude linked imports, report exclusions and partial overlaps.|
|Mapping coverage|Uniquely reviewed mappings / distinct source-version raw label keys. Also count ambiguous, excluded and unknown keys.|
|Abstention|Unknown or review-only outputs / verified eligible classification attempts. Report identity abstentions separately.|
|Cost and latency|All attributable requests including retries / correctly resolved unique entities per provider, counting batches once. Show controls separately. Median and nearest-rank p95 of wall seconds per attempt by status, plus total wait separately.|

## Proposed gates, subject to human approval

Before Phase 2B engineering require reviewed field rights for at least one identity channel, a repeatable bounded read path for both entity types, at least one verified recording per stratum and a reviewed live/remix negative pair. Require separate outcomes on every attempt and zero silent ambiguous joins. These are minimum experiment gates, not accuracy targets. Before 2C require frozen disjoint references, independently reviewed labels at both depths and predeclared decision thresholds based only on tuning. Keep ambiguous or sparse cases visible. A feasibility sample cannot estimate global performance.
