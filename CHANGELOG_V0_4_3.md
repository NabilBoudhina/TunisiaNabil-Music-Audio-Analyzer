# TNMAA V0.4.3 — Statistical Analysis & Research Intelligence

## Added
- Descriptive statistics for numeric scalar measurements shared by all selected analyses: N, mean, sample standard deviation, median, quartiles, minimum and maximum.
- Pearson product-moment and Spearman rank correlation matrices, with exploratory p-values.
- Standardized PCA using z-scores and an SVD implementation; reports explained-variance ratios, component loadings and analysis scores.
- Exploratory hierarchical clustering using Ward linkage and Euclidean distance on standardized measurements.
- API endpoint `POST /api/statistics/analyze`, accepting either a project ID or a list of analysis IDs.
- A trilingual statistical analysis panel in the research project workspace.

## Methodological safeguards
- Uses only numeric scalar measurements that are present in every selected analysis; does not invent or impute measurements.
- Excludes identifiers, duration, sample rate and channel count from the default feature matrix.
- Exposes sample size and methodological limitations with each result.
- Correlations and p-values are exploratory; no multiple-comparison correction is applied.
- PCA and clustering are descriptive/exploratory and do not establish causation, influence, or stylistic similarity.

## Compatibility
- Existing analyses, SQLite tables, audio-analysis modules, project/session management, benchmark links, reports and exports are retained.
- No destructive database migration is introduced.
