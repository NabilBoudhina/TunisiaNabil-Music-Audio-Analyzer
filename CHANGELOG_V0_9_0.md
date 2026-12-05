# TNMAA V0.9.0 — External Dataset Validation

## Added
- Separate `external_test_annotations` and `external_test_reviews` SQLite tables.
- External audio-segment feature extraction with human-supplied labels and independent review.
- External test readiness report, including class coverage, accepted/pending/rejected counts and exact source-hash overlap checks.
- Fixed external evaluation for Nearest Centroid, k-NN (k=3) and Gaussian Naive Bayes.
- Per-class Precision, Recall and F1, Accuracy, Macro-F1, confusion matrices and per-recording predictions.
- Arabic, French and English external-test interface.

## Methodological safeguards
- External test annotations are stored separately and never included in training queries.
- Only accepted training labels and accepted external labels are used.
- Exact SHA-256 source overlap between training and external test is blocked.
- Feature dimensions are aligned across both sets; standardization is fitted on training data only.
- External labels must cover all training classes; unseen labels are rejected.
- External data are described as a frozen fixed test collection, not a tuning set.

## Limitations
- Exact SHA-256 does not detect alternate encodings or excerpts from the same performance.
- At least one external source recording per class is required to run; three or more are recommended.
- Results are conditional on the dataset, annotations, feature extraction and baseline algorithms.
- This release does not claim production-level instrument recognition or broad generalization.
- Existing database tables are retained; two new tables are added with `CREATE TABLE IF NOT EXISTS`.
