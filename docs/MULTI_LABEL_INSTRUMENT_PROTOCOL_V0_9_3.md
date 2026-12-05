# Multi-label instrument-presence protocol — V0.9.3

## Purpose and scope
This module represents polyphonic segments where more than one instrument is audible. It adds human-supplied presence labels to existing training segments; it does not infer instrument identity from audio automatically.

## Annotation workflow
1. Import and annotate a segment in the existing Timbre Dataset Lab.
2. Have the parent segment annotation reviewed and accepted.
3. Add one presence label per audible instrument. Repeat for all audible instruments in that segment.
4. Record an evidence note and confidence estimate where useful.
5. Have each presence label reviewed independently. Only accepted parent segments and accepted presence labels are eligible for evaluation.

## Evaluation
- Labels are represented as a multi-hot vector for each annotated segment.
- The baseline is standardized one-vs-rest nearest-centroid. Positive and negative centroids are estimated for each instrument label.
- The deterministic holdout operates on source-recording SHA-256 groups, not individual segments. No source recording may appear in both train and test.
- Standardization statistics are fitted on training segments only.
- Metrics: per-label precision/recall/F1, macro-F1, micro precision/recall/F1, Hamming loss and exact subset accuracy.
- Readiness requires at least two eligible instrument labels, each represented by three or more independent source recordings. Labels below that threshold remain visible as warnings but are excluded from the current baseline. The split retains at least two training recordings per eligible label; each eligible label also needs positive and negative training segments.

## Critical assumptions and limitations
- Multi-label metrics assume exhaustive presence/absence annotation for each segment. If an audible instrument is omitted, it is treated as absent and may be counted as a false negative.
- The source hash detects exact file reuse, not alternate encodings, excerpts or different edits of the same performance. Provenance review remains necessary.
- Nearest-centroid is a transparent exploratory baseline, not a state-of-the-art model, source separator or production recognizer.
- A single deterministic holdout can be unstable. Do not claim generalization from a small dataset. Keep a genuinely independent external test set frozen for final evaluation.
- Label confidence is retained as annotation metadata; this initial baseline does not weight model fitting by confidence.
- Performance is not established until the user's real, rights-cleared recordings have been collected, reviewed and evaluated.
