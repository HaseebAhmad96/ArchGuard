# Revision development rubric

Each case references synthetic findings by key, with optional /severity (default high).
Fields in the dictionary are category, title, observation, recommendation and impact.
Concatenate extra text and verbatim observations once each for the proposal. Use identical
fixture defaults for non-scored fields. Expected entries are previous index, current index
and status separated by colons. A dash means no link. Do not supply labels or keys to matching.

* Pair the same mechanism on the same component even when wording or category changes.
* Changed requires a documented change to that risk or its relevant business constraint.
  A severity disagreement alone is insufficient. Unresolved includes paraphrases.
* Resolved and new require affirmative evidence of remediation or introduction in the pair.
  Silence, a partial review and unclear identity require review. Repeated candidates in the
  duplicate fixture are intentionally left unpaired. Each index occurs exactly once.
* Score one-to-one links by micro precision, recall and F1. Score changes as exact
  (case, previous, current, status) events with per-status F1 and macro mean over observed
  classes. Wrong links count as both a miss and a false positive. False resolution and
  false new rates use predicted events of that status as denominators. Abstentions use all
  emitted events. Mark undefined fractions null.
* Tune on the first two of each group of four, check on the next two. This shared-vocabulary
  development set is not independent or held out. The comparison isolates tracking from
  generation errors. Keep Phase 9 cases separate.
