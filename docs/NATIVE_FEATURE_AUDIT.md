# Native Spotify audit · 13 December 2026

The observations below come from one user's mobile account. App version and rollout are unknown. No account, playlist or screenshot was accessed for this audit. The final column contains design inferences, not observations.

| Evidence | Finding | Product decision |
|---|---|---|
| User observed | Recently added showed newest first. Title, artist and album each sorted both ways. Returning to Custom restored the underlying sequence unchanged. | Target the custom order. Explain how to return to it to inspect results. Omit display sorts. |
| User observed | Select supported bulk add to another playlist, removal and queueing. Edit moved selected tracks within custom order or to either end and supported removal. | Delegate these operations. Keep draft editing for moves across sections, whole artist blocks and deliberate overrides. |
| User observed | Could not locate labeled genre sections or collapsible artist groups. Availability elsewhere is unknown. | Model the tree locally. Only ordered positions would reach Spotify. |
| User observed | Local entries could be added, moved and removed. History showed changes and earlier versions for preview. Restoration recovered original order and removed local entries. | Delegate past-version restoration where available. This observation says nothing about restoring audio files. |
| Official [Spotify Support](https://support.spotify.com/us/article/save-recover-playlists/) | History covers 30 days for creators and collaborators. Instructions cover mobile and tablet. The separate 90-day process concerns deleted playlists. | After verified success show the guidance below. Do not assume desktop parity, universal availability or coverage of API changes. |
| Official [Web API](https://developer.spotify.com/personal/documentation/web-api/concepts/playlists) | Local entries support positional reorder. Adding or replacing with local URIs is unsupported. | Never rebuild. Actual behavior through this account's API is untested. Halt if safe movement cannot be established. |

## Spotify Actions experiments

| Evidence | Finding | Product decision |
|---|---|---|
| User observed | Full genre organization appeared inaccurate. Explicit grouping instructions still left some same-artist songs apart. | Evaluate genre quality independently and enforce artist continuity as a checked invariant. |
| AI reported | Genre sorting of whole artist blocks could not be guaranteed. | Contract blocks before sequencing. |
| User observed | Local entries blocked automatic reorder. | Keep the default local tail and verify every slot before any future move. |
| AI reported | Its workflow required rewriting with valid catalog track URIs. | Do not infer a platform-wide limit or adopt that strategy. |
| User observed | After removing locals, organizing the last 20 tracks ran but the result seemed arbitrary. | Show the exact selected positions, proposed changes and style evidence. Never ask users to remove locals for optimization. |
| User observed | The request to organize the five most recent additions failed. | Distinguish recency from position and offer explicit selection. |
| AI reported | Full view lacked timestamps and large-list samples were randomized. | Require complete pagination and check [timestamp coverage](FEASIBILITY.md). No inference about API schema from an assistant response. |
| Untested | Recurring maintenance and structure-preserving organization were not tried. | No comparative claim. Test preservation independently on synthetic inputs. |

AI explanations are unverified descriptions of a particular workflow. These experiments establish neither internal implementation nor prevalence.

## Proposed guidance after confirmed success

On mobile or tablet, open the playlist you created or collaborate on. Choose **History** in the toolbar, preview the desired version and select **Restore this version** if appropriate. Check the preview for later changes you might lose. Spotify documents a 30-day window. If History or that version is missing, recovery cannot be promised.

This advice applies after completion. During uncertainty, stop, reconcile observed state and require fresh review before continuing. Native History cannot prevent concurrent changes or replace execution checks.
