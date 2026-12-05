# Music Structure × Audience Retention Protocol — V1.5.0

## Purpose
Align manually documented musical sections with researcher-supplied YouTube audience-retention curves, and optionally explore section-level relationships with measured audio descriptors.

## Inputs
1. Retention curve points imported through the V1.4.0 workflow.
2. A section-map CSV containing `Video ID`, `Section label`, `Start seconds`, `End seconds`; `Sample type` should match the retention curve.
3. Optional section descriptors: `Mean LUFS`, `RMS dBFS`, `Spectral Centroid Hz`, `Tempo BPM`, and `Energy`.

## Computation
- Section boundaries are checked for non-negative start, positive duration and overlap within a video/sample group.
- Retention values at section boundaries are linearly interpolated from adjacent supplied points.
- Mean section retention is calculated by trapezoidal integration across the section duration.
- A section outside the curve's time coverage is marked `outside_curve_coverage` and excluded from aligned summaries.
- Pearson r is computed for each optional audio descriptor against mean section retention when at least three matched sections exist and both variables vary.

## Interpretation
- Section labels and boundaries are researcher-defined, not automatically detected.
- Audio descriptors must be measured separately and supplied with documented methods and units.
- Correlations do not establish causation or algorithmic preference. They are especially unstable with few sections and may be confounded by section order, lyrical content, visual edits, audience composition, paid promotion and other factors.
- Compare only compatible retention definitions, curve sampling, video versions and reporting windows.
- Synthetic test data validate code paths only and must never be cited as empirical findings.
