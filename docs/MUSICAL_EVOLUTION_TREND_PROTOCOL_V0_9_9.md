# Musical Evolution & Trend Analysis Protocol — V0.9.9

## Purpose
Describe year-to-year changes in measured audio features for the linked reference recordings in a benchmark set, while keeping an experimental case study separate.

## Unit of analysis
One linked audio analysis per benchmark track. The benchmark track year is used as the time coordinate. The tool does not infer release dates or recording dates beyond the year already stored in the benchmark record.

## Eligible observations
Only tracks marked `reference` and linked to a saved analysis are used to fit a trend. Tracks marked `experimental` are returned as separate observations and excluded from the fit. Missing measurements remain missing.

## Statistics
For a metric with at least three observations from three distinct reference years, estimate the ordinary least-squares slope per year and Pearson correlation between year and metric. These are descriptive statistics. No inferential p-value or causal claim is produced.

## Metric families
- Dynamics: integrated LUFS, LRA approximation, sample/true peak, RMS, crest factor.
- Spectral: centroid, bandwidth, rolloff, flatness.
- Frequency distribution: available energy percentages from the stored frequency-band object.
- Rhythm: tempo estimate and selected onset/beat descriptors when available.
- Stereo: correlation and side-to-mid ratio when available.

## Interpretation constraints
A positive slope means the measured feature increased over the observed reference years; a negative slope means it decreased. Neither direction is inherently better. A trend based on few songs, non-uniform genres, different mastering contexts, or incompatible analyzer settings must be interpreted cautiously. Frequency-band percentages must only be compared when feature definitions and analysis settings are compatible. Experimental-track values are not appended to the reference trend line.

## Reproducibility
The API returns per-track year, title, value, and analysis ID, as well as the number of observations and fit statistics. CSV export preserves the per-observation structure. The original saved analysis records remain unchanged.
