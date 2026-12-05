# Permutation Importance Stability — V0.8.3

TNMAA V0.8.3 extends held-out permutation feature importance with summaries calculated separately within each repeated recording-group holdout.

For each feature and model:
- `repeat_mean_drop_mean`: mean of the within-repeat permutation Macro-F1 drops.
- `repeat_mean_drop_std`: standard deviation of those repeat-level means.
- `positive_repeat_fraction`: fraction of grouped repeats in which the mean drop was greater than zero.
- `mean_rank`: average rank of the feature when features are ranked within each repeat by repeat-level mean drop.
- `rank_std`: standard deviation of those within-repeat ranks.
- `repeat_observations`: number of grouped holdout repeats contributing to the summary.

Existing `macro_f1_drop_mean`, `macro_f1_drop_std` and `permutation_observations` remain available for backward compatibility.

## Interpretation limits

These are descriptive split-sensitivity diagnostics. Repeated grouped holdouts overlap in their training/test source sets and are not independent draws; therefore the reported standard deviations and positive-repeat fractions must not be presented as inferential confidence intervals or formal hypothesis tests. Feature correlations can distribute or mask importance. Results describe the current accepted-label dataset, feature extraction procedure and baseline model only. External recording-level validation remains necessary.
