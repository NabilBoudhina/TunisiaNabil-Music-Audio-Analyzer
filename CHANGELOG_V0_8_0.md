# TNMAA V0.8.0 — AI Model Validation & Research Engine

## Scope
This release strengthens the research-validation workflow for the existing human-labelled instrument dataset. It does **not** claim to deliver a production-ready instrument recognizer or a pretrained AI model.

## Added
- Repeated deterministic recording-group holdout evaluation for the standardized Nearest Centroid baseline.
- The evaluation uses human-accepted annotations only; pending and rejected labels are excluded and reported.
- Per-repeat Accuracy and Macro-F1, aggregate mean and population standard deviation, and per-class Precision / Recall / F1 summaries.
- Explicit source-recording hash overlap checks for every repeat.
- A browser interface action to run ten repeats and inspect repeat-level results.
- API endpoint: `POST /api/dataset/instrument-repeated-evaluation?repeats=10` (3–30 repeats).

## Method and limitations
- All segments sharing the same source-file SHA-256 are aggregated before splitting and remain wholly in train or test for each repeat.
- The procedure is **repeated grouped holdout**, not k-fold cross-validation.
- Mean and standard deviation describe sensitivity to the selected deterministic splits; they do not establish external generalization.
- The baseline remains standardized Nearest Centroid. It is not a trained production classifier, and results depend on dataset size, annotation quality, recording conditions and selected acoustic descriptors.
- An independent external test collection and expert-reviewed labels remain necessary before making scientific performance claims.

## Compatibility
- Existing single grouped-holdout baseline endpoint remains available.
- Existing database tables and legacy analysis records are unchanged; no schema migration is required.
- Existing analysis modules, exports, project tools and dataset annotation/review workflow are retained.
