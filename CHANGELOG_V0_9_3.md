# TNMAA V0.9.3 — Advanced Multi-Label Instrument Presence

## Added
- Multi-instrument presence labels attached to an existing, human-annotated training segment. A segment can carry several labels (for example, Oud + Darbuka + Violin).
- Separate confidence, annotator, evidence note, and independent pending/accepted/rejected review status for every instrument-presence label.
- New API endpoints to create/list/review labels, inspect multi-label dataset readiness, and run an exploratory multi-label baseline.
- A one-vs-rest standardized nearest-centroid baseline with per-label precision/recall/F1, macro/micro F1, Hamming loss, subset accuracy and source-group audit hashes.
- Recording-level grouped holdout: all segments from one source recording stay on one side of the split. Only accepted segment reviews and accepted presence labels enter evaluation.

## Methodological safeguards
- The evaluation requires at least two eligible instrument labels, each with three independent recordings, at least two training recordings per eligible label, and both positive and negative training segments. Underrepresented labels remain visible as warnings and are excluded from the current baseline.
- The model is explicitly exploratory, not a production instrument recognizer or source-separation model.
- Exhaustive presence/absence annotation is required for meaningful multi-label metrics. Missing labels can otherwise become false negatives.
- Feature standardization is fitted on training segments only. Source hashes are checked for train/test disjointness.
- Existing single-label training, external-test collections, project analyses and prior measurements are retained.

See `docs/MULTI_LABEL_INSTRUMENT_PROTOCOL_V0_9_3.md`.
