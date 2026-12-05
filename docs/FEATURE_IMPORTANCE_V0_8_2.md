# TNMAA V0.8.2 — Permutation Feature Importance

## Purpose
V0.8.2 extends the V0.8.1 exploratory classifier benchmark with held-out permutation feature importance. It helps researchers inspect which extracted acoustic dimensions the three baseline classifiers rely on within the current dataset.

## Procedure
1. Reuse the exact deterministic recording-group train/test splits from the model comparison.
2. Fit feature standardization on the training split only.
3. Compute baseline Macro-F1 on the untouched test split.
4. For each feature dimension, shuffle that column among test recordings while keeping all other columns unchanged.
5. Re-score the already fitted classifier. Do not refit the classifier or scaler on the permuted test data.
6. Repeat each feature permutation five times per split using deterministic seeds.
7. Define importance as `baseline test Macro-F1 - permuted test Macro-F1` and summarize the distribution across repeats and permutations.

## Interpretation
- Positive values indicate that shuffling the feature reduced held-out Macro-F1 for that split/model.
- Values near zero indicate little measured effect in this evaluation.
- Negative values can occur because of sampling variability or because the feature is unhelpful on the held-out sample.
- Correlated descriptors can share, mask, or redistribute importance.
- Importance values are specific to the current dataset, feature extraction, classifier, and grouped splits. They are not causal effects, universal acoustic importance, or proof of an instrument's defining physical property.

## Limitations
The current dataset gate is intentionally modest and the held-out groups may be few. Permutation importance can therefore be unstable. It should be treated as exploratory diagnostics, not as a basis for deleting features or making scientific claims without larger independent collections and expert review.
