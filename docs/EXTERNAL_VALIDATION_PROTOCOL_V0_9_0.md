# TNMAA V0.9.0 — External Validation Protocol

## Dataset separation
Training annotations remain in `timbre_dataset_annotations` with review state in `timbre_annotation_reviews`. External annotations are written to separate tables, `external_test_annotations` and `external_test_reviews`. Model-training queries read only accepted training annotations. External-evaluation queries read only accepted external annotations.

## Evaluation
The three baseline classifiers are trained using accepted training recordings. Multiple labelled segments from one source recording are aggregated by source-file SHA-256 and class. Exact source hashes shared across training and external collections are rejected. Feature dimensions are restricted to those present in both collections. Standardization parameters (mean and standard deviation) are estimated on training vectors only and then applied unchanged to external vectors.

The external collection must cover all classes represented in training. External-only labels are rejected. Accuracy, Macro-F1, per-class Precision/Recall/F1, confusion matrices and per-recording predictions are reported for the fixed external collection.

## Minimum sample guidance
One independent external source recording per class is the minimum operational requirement, not a strong statistical sample. Three or more are recommended as an initial floor; substantially larger and more diverse external collections are needed for stable generalization estimates.

## Freeze policy
The external test collection must not be used for hyperparameter tuning, model selection, threshold selection or iterative feature design. If its results influence development decisions, it is no longer an untouched external test set; a new independent test collection should be curated.

## Limitations
SHA-256 checks catch exact file reuse only. They do not detect alternate encodings, edits, excerpts or different files derived from the same performance. Provenance review is required. The baseline classifiers are exploratory and are not production-ready instrument recognition models.
