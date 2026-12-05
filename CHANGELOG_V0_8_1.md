# V0.8.1 — Exploratory Instrument Model Benchmark

- Added side-by-side evaluation of standardized Nearest Centroid, inverse-distance k-NN (k=3), and Gaussian Naive Bayes.
- All classifiers use the same deterministic repeated recording-group holdout splits.
- Feature scaling is fitted on training recordings only in each repeat.
- Added per-model Accuracy and Macro-F1 mean/standard deviation, repeat-level metrics, confusion matrices, and leakage checks.
- The new API uses human-accepted annotations only and reports pending/rejected counts.
- Added a trilingual interface action for model comparison.
- No database schema migration; existing analysis, project, annotation and review data are retained.
- This is exploratory model benchmarking, not nested cross-validation, final model selection, or a production instrument recognizer.
