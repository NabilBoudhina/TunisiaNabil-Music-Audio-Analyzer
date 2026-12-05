# V0.7.1 — Dataset Governance & Annotation QA

- Added a separate human-review table for pending, accepted, and rejected annotation decisions.
- Added an annotation quality audit for missing metadata, non-specific labels, duplicate segment ranges, and overlapping labels that need human verification.
- Added review controls and quality summaries to the trilingual dataset workspace.
- Preserved original annotation rows and feature payloads; existing annotations default to pending review.
- Added unit tests for audit flags, duplicate detection, overlap warnings, and review-status aggregation.
- Important: overlap warnings are not errors; they can reflect legitimate polyphony. The audit does not establish instrument ground truth and does not add a trained recognition model.
