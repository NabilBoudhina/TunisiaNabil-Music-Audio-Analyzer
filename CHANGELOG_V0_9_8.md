# TNMAA V0.9.8 — Academic Benchmark Report

## Added
- Academic PDF export for saved reference-benchmark reports: `/api/benchmarks/{set_id}/report.pdf`.
- Arabic (default), French, and English report labels.
- Dataset coverage, linked-track inventory, reference descriptive statistics, experimental-track deviations, optional Z-score chart, and methodological notes.
- Dashboard PDF download link alongside the existing CSV export.
- Report generation timestamp and explicit descriptive-interpretation warning.

## Research safeguards
- Reads only the benchmark report's linked saved analyses.
- Missing/unlinked tracks remain explicitly unmeasured; no imputation or synthetic measurements are introduced.
- Z-scores are shown only when the reference sample standard deviation is defined and positive.
- PDF labels Z-scores as descriptive deviations, not artistic quality, influence, copying, causation, or similarity.

## Verification
- Automated tests include PDF response signature and content disposition.
- Synthetic records in tests validate the reporting pipeline only; they are not real-song measurements or Demucs quality validation.
