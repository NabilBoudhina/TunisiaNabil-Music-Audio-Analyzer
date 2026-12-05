# V0.8.2 — Permutation Feature Importance

- Added held-out permutation feature importance to all three V0.8.1 baseline classifiers.
- Uses identical recording-group splits, training-only scaling, deterministic shuffles, and five permutations per feature per split.
- Displays top feature contributions in the instrument model comparison interface in Arabic, French, and English.
- Documents interpretation limits, including correlated features and small held-out groups.
- Preserves V0.8.1 model comparison, accepted-annotation policy, database schema, and prior analysis modules.
