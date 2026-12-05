# V0.8.3 — Permutation Importance Stability & Rank Consistency

- Retains V0.8.2 held-out permutation feature importance for all three baseline classifiers.
- Adds per-feature repeat-level mean importance across the existing grouped splits.
- Reports positive-repeat fraction, mean rank, rank standard deviation, and repeat-level mean/std.
- Updates the trilingual model-comparison cards to expose stability and rank consistency.
- Adds regression tests for bounds, repeat counts, and deterministic model-comparison behavior.
- No database schema migration; existing annotations, reviews, analyses, projects and sessions remain compatible.

## Interpretation
These values describe sensitivity to the selected repeated grouped holdout splits. They are not inferential confidence intervals, causal explanations, universal acoustic importance, or evidence of performance on external recordings. Correlated features may share or mask importance.
