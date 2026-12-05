# TNMAA V0.9.1 — Tunisian & Global Music Dataset

## Scope

This release extends the dataset workflow beyond Tunisian recordings to Arabic, Maghrebi, African and global repertoires. It keeps cultural/style metadata separate from instrument-family annotations and acoustic feature vectors.

## Added

- A starter taxonomy endpoint covering geographic regions, musical traditions, genres and rights-status values.
- Recording-level provenance metadata keyed by the SHA-256 source recording and dataset partition (`training` or `external_test`).
- Metadata fields: recording title, artist/performer, country, region, tradition, genre, subgenre, recording year, source reference, rights status, license name and notes.
- Metadata capture integrated into both training annotations and the separate external-test annotation workflow.
- Catalog listing endpoint and CSV export for provenance metadata.
- Arabic, French and English interface labels for the new metadata fields.

## Methodological safeguards

- Genre/tradition metadata is not treated as an instrument label or classifier target.
- External-test provenance remains partitioned from training provenance.
- Recording metadata is keyed by source hash, so multiple annotated segments from one source share one recording-level metadata record within that partition.
- Rights status is recorded explicitly; `unknown` is the default and does not imply permission. Users should only analyze and retain recordings they are authorized to use.
- The taxonomy is a starter controlled vocabulary, not a definitive ethnomusicological classification. Local and specialist terminology can be entered in free-text fields.
- No real-world audio recordings, cultural labels, or model-performance results are fabricated or seeded.

## API

- `GET /api/dataset/music-taxonomy`
- `GET /api/dataset/recording-metadata?partition=training|external_test`
- `GET /api/dataset/recording-metadata.csv`
- Training and external annotation upload endpoints now accept the recording metadata fields documented above.

## Compatibility

All v0.9.0 tables, annotations, external-test records, evaluation runs and existing analysis data remain intact. The new metadata table is created idempotently at startup.
