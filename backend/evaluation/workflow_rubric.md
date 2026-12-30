# Phase 5 development rubric

Freeze these six synthetic cases before inference. Never include expected labels in model input.
Match each finding once to an explicit expected mechanism and consequence, allowing paraphrases.
Count each label at most once. Additional findings about the same mechanism and consequence
are duplicates and unmatched predictions. Unlisted findings receive no credit, even if plausible.
Review ambiguous findings by hand. This is a closed-label development exercise, not a benchmark.
Record micro precision, recall and F1 across the seven labels. Use null for a zero denominator.
For a partial or failed audit count missing labels as misses. Track incomplete coverage explicitly.
The control contributes false positives only. Citation counts measure provenance, not semantic support.
Measure recovery separately using deterministic fault injection.
