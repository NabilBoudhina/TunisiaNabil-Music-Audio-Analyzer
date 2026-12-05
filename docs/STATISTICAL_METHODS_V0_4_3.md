# TNMAA Statistical Methods — V0.4.3

## Scope and input selection

The statistical endpoint operates on analyses already stored in the TNMAA SQLite library. A caller selects either a research project or explicit analysis IDs. The default feature matrix contains numeric scalar values that are present in every selected analysis. Nested numeric scalar values are represented by dotted paths. Boolean values, identifiers, sample rate, channel count and duration are excluded. No values are synthesized, interpolated or imputed.

The endpoint returns an error if fewer than two analyses or fewer than two common numeric features are available. A feature list may optionally be supplied to restrict the analysis to known common fields.

## Descriptive statistics

For each feature, TNMAA reports sample count, arithmetic mean, sample standard deviation (ddof=1), median, first and third quartiles, minimum and maximum. These describe the selected sample and should not be treated as population estimates without an appropriate sampling design.

## Correlation

- **Pearson's r** measures linear association between two numeric features.
- **Spearman's rho** measures rank-based monotonic association.
- Two-sided p-values are returned as exploratory diagnostics. They are not corrected for multiple comparisons and are not reliable evidence by themselves when sample sizes are small or the sampling assumptions are not met.
- Constant features have undefined pairwise coefficients; these are returned as `null`, not coerced to zero.

## Principal Component Analysis (PCA)

Features are standardized using their sample mean and sample standard deviation. A zero-variance feature is divided by 1 after centering, leaving a zero column. PCA is computed through singular value decomposition of the standardized matrix. The response includes explained-variance ratios, component loadings and per-analysis component scores. Components are mathematical combinations of the supplied variables; interpretation requires subject-matter judgment.

## Hierarchical clustering

For three or more analyses, TNMAA applies Ward linkage to Euclidean distances calculated from the standardized feature matrix. The displayed cluster count is capped at three (and at n−1). With exactly two analyses, the response reports their standardized Euclidean distance and assigns each to a separate singleton cluster. Cluster labels are arbitrary identifiers, not quality ranks or genre labels.

## Interpretation safeguards

These analyses are exploratory and depend on the selected tracks, features, preprocessing and sample size. Correlation does not imply causation. PCA and clustering do not demonstrate artistic influence, borrowing, perceptual similarity or musical quality. Results should be reported with the track sample, feature definitions, units, analysis version and listening/musicological evidence. The current implementation uses complete cases across the selected tracks and does not apply multiple-comparison correction.
