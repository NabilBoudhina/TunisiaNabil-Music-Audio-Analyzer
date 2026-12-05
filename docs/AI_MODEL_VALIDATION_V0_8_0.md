# TNMAA V0.8.0 — AI Model Validation & Research Engine

## Purpose
V0.8.0 adds a more stable evaluation procedure for the existing instrument-family baseline. It does not add a pretrained model and does not turn the nearest-centroid baseline into a production instrument recognizer.

## Evaluation data policy
The new endpoint selects only rows whose review status is `accepted`. Pending and rejected annotations are excluded. The response reports the counts by review status so the researcher can see how much data was excluded.

## Repeated recording-group holdout
1. Numeric acoustic features are flattened from the stored feature payloads.
2. Segments are aggregated by source-file SHA-256 and instrument family.
3. A deterministic grouped holdout is created for each repeat. Every class must appear in the test set, and at least two independent source recordings per class must remain in training.
4. Standardization parameters are calculated on the training set only.
5. A standardized Nearest Centroid baseline predicts test recording groups.
6. Accuracy, Macro-F1 and per-class Precision / Recall / F1 are summarized across repeats using the mean and population standard deviation.
7. The API checks that no source-file hash occurs in both training and test groups for any repeat.

The procedure is repeated grouped holdout, **not** k-fold cross-validation. The mean and standard deviation describe sensitivity to the selected splits, not external generalization. Repeated holdouts may reuse a source recording as test data in different repeats; this is expected and is disclosed in the output.

## API
`POST /api/dataset/instrument-repeated-evaluation?repeats=10`

The `repeats` parameter must be between 3 and 30. The endpoint returns HTTP 409 when the accepted dataset does not meet the minimum class and independent-recording requirements.

## Scientific limitations
- A single baseline algorithm is evaluated; no hyperparameter tuning or model selection is performed.
- Source-file SHA-256 grouping prevents segment leakage from identical source files, but it cannot detect alternate encodings, excerpts from the same performance, or near-duplicate recordings with different hashes.
- Human acceptance is a workflow status, not proof that every label is correct. Expert adjudication and inter-annotator agreement remain important.
- Polyphonic mixtures and overlapping sources remain difficult classification cases.
- A genuinely independent external collection is required before claims about performance on unseen real-world recordings.
