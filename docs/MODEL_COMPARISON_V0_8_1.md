# TNMAA V0.8.1 — Exploratory Instrument Model Benchmark

## Purpose
V0.8.1 compares three lightweight classification baselines on the same repeated recording-group holdout splits: standardized Nearest Centroid, inverse-distance k-Nearest Neighbours (`k=3`), and Gaussian Naive Bayes. It is an algorithm benchmark for research exploration, not a production instrument recognizer.

## Data policy
The API selects only annotations with review status `accepted`. Pending and rejected records are excluded and their counts are returned. Segments are aggregated by source-file SHA-256 and instrument family before splitting.

## Evaluation procedure
1. Keep numeric feature dimensions shared by every usable annotation.
2. Aggregate multiple segments from the same source recording and family into one mean feature vector.
3. Create deterministic repeated grouped holdout splits using the existing V0.8.0 splitter.
4. Fit feature standardization on the training data only for each split.
5. Evaluate all three classifiers on the exact same train/test groups for each repeat.
6. Report Accuracy and Macro-F1 mean and population standard deviation, plus repeat-level per-class metrics and confusion matrices.
7. Verify that source SHA-256 hashes do not cross the train/test boundary.

## Algorithms
- **Nearest Centroid:** predicts the class whose standardized training centroid is closest by Euclidean distance.
- **k-NN (k=3):** predicts from up to three nearest training recordings using inverse-distance weighted voting.
- **Gaussian Naive Bayes:** estimates per-class feature means and variances from training data, with a small variance floor for numerical stability.

## API
`POST /api/dataset/instrument-model-comparison?repeats=10`

`repeats` must be between 3 and 30. Only human-accepted annotations are included. HTTP 409 is returned if the dataset fails the minimum readiness gate.

## Interpretation and limitations
- The Macro-F1 ordering is exploratory, not an unbiased final model selection. There is no nested validation, hyperparameter tuning, or locked external test set.
- Repeated grouped holdout is not k-fold cross-validation. Its standard deviation reflects split sensitivity, not a confidence interval for real-world performance.
- Grouping uses exact source-file SHA-256. Alternate encodings or excerpts from the same performance may evade duplicate detection.
- The dataset may be small, imbalanced, polyphonic, or affected by recording conditions. Accepted labels still require expert review.
- The benchmark does not establish that one algorithm will generalize best to unseen instruments, performers, rooms, or recording devices.
