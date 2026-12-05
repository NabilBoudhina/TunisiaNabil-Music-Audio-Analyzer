# TNMAA V0.7.1 — Dataset Governance & Annotation Quality Assurance

## Purpose

V0.7.1 adds an audit and human-review layer for the manually labelled timbre/instrument dataset introduced in V0.6.2 and evaluated provisionally in V0.7.0. It does not train a new classifier and does not infer instrument identity.

## Added workflow

- Each annotation can be marked `pending`, `accepted`, or `rejected` by a named reviewer.
- Review decisions and notes are stored separately from the original annotation and acoustic feature payload.
- The quality audit reports missing annotator names, missing instrument descriptions, non-specific `unknown`/`other` families, pending reviews, exact duplicate time ranges, and overlapping annotations with different family labels.
- Family, annotator, evidence-source, and review-status counts support dataset curation.

## Interpretation

Automated flags are prompts for inspection, not automatic corrections. Overlapping annotations with different instrument families may represent legitimate polyphony, multiple microphones, or a mixed recording. They must not be rejected solely because they overlap. Duplicate time ranges may also be intentional when separate annotators independently label the same segment.

The `accepted` status records a human review decision; it does not guarantee ground truth. The reviewer and evidence source should be documented. For stronger research datasets, use expert-reviewed labels, independent annotators, a written annotation protocol, and adjudication for disagreements.

## API

- `GET /api/dataset/annotation-quality` — quality summary and review flags.
- `PATCH /api/dataset/timbre-annotations/{annotation_id}/review` — form fields: `status`, `reviewer`, optional `review_note`.
- `GET /api/dataset/timbre-annotations` — now includes review status and reviewer fields.

## Compatibility

The original `timbre_dataset_annotations` table and its feature JSON are retained. A new `timbre_annotation_reviews` table is created idempotently. Existing annotations appear as `pending` until reviewed. No prior acoustic features or analysis records are rewritten.
