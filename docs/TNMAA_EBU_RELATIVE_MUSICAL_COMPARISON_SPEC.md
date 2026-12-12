# TNMAA — EBU Reference and Relative Musical Comparison
## Product and methodological specification (proposed)

**Status:** Proposed feature specification; not implemented in the application.
**Branch:** `feature/ebu-relative-musical-comparison`
**Baseline:** `79345df7e4f13a2f7835d97a6df09025ddeb9866`

## 1. Governing principle

> EBU is a technical reference, not an aesthetic standard.

TNMAA uses EBU loudness and true-peak recommendations/specifications as technical measurement references where applicable. These measurements must not be interpreted as a universal definition of musical quality, artistic merit, or production superiority.

Every musical work retains its own artistic identity. Comparison is descriptive and interpretive, not a competition or ranking.

## 2. Purpose of the comparison feature

The feature helps a researcher or producer:
- describe similarities and differences between selected works;
- inspect technical measurements in context;
- relate production choices to audible and measurable characteristics;
- document change across a corpus or period without declaring one work the ideal reference.

A selected reference track is a comparison anchor only. It is not a target curve, quality benchmark, or preferred artistic model.

## 3. Separate analytical layers

### A. Technical measurement layer
Display available measurements with units, method/version, sample rate, channel layout, and measurement status. Examples include:
- Integrated Loudness (LUFS);
- Loudness Range (LU);
- True Peak (dBTP);
- RMS / sample peak, where defined by the analyzer;
- frequency-band energy and stereo descriptors, with their calculation method stated.

EBU conformity status must be shown separately from measured values. A value being displayed does not imply that the complete meter has passed EBU validation.

### B. Musical identity layer
Describe musical context without forcing it into one numeric quality score. Depending on available data, this may include:
- genre/style and stylistic context;
- tempo, rhythmic organization, and groove;
- melodic and harmonic characteristics;
- instrumentation and arrangement;
- form/structure;
- production and sound-design choices.

Automated descriptors should be labelled as estimates and remain open to human correction.

### C. Comparative interpretation layer
Present:
- absolute values for each work;
- differences between works, with units;
- optional normalized visualizations where technically justified;
- short neutral interpretations that describe the difference without ranking the works.

## 4. Comparison rules

1. Never produce an overall artistic-quality score or winner.
2. Never label a track “best” or “worst” based solely on LUFS, LRA, True Peak, spectral balance, or stereo width.
3. Do not assume louder is better, wider is better, more bass is better, or a flatter spectrum is universally preferable.
4. Do not impose a single target curve across different genres, arrangements, eras, or artistic intentions.
5. Make the reference track optional and clearly identify it as a user-selected anchor.
6. Show the measurement method and uncertainty/limitations where known.
7. Distinguish technical compliance (e.g., a delivery ceiling) from artistic evaluation.
8. If data is missing or a method is not validated, display “not measured” or “not validated”; do not infer a pass.
9. Preserve the original measured values. Any normalization or alignment must be a separate view and must not overwrite source measurements.
10. Interpret differences in musical and production context; do not infer artistic intent from measurements alone.

## 5. Suggested interface

### Comparison overview
For every selected track, show its title and the technical/musical descriptors available. Use neutral visualizations and avoid medal, leaderboard, ranking, or winner/loser metaphors.

### Metric detail
For each metric, show:
- metric name and unit;
- measured value per track;
- difference from the selected anchor, if one exists;
- applicable EBU document/version, where relevant;
- validation state: validated / partially validated / not validated;
- explanatory note and known limitations.

### Interpretation panel
Use neutral language such as:
- “Track A has a higher integrated loudness measurement than Track B.”
- “The measured LRA differs by … LU.”
- “The two works show different low-frequency energy distributions.”
Avoid evaluative language such as “Track A is superior” or “Track B has an incorrect mix” unless a specific technical delivery requirement has demonstrably been breached.

## 6. EBU reference and validation wording

Use the following distinctions in the product and reports:
- **Measured:** TNMAA produced a value.
- **Tested:** a defined test signal or reference case was run.
- **Validated against specified test cases:** results met the stated acceptance criteria for the identified cases.
- **Conformity not established:** the full applicable test scope has not been completed or independently reviewed.
- **Certified:** use only if a competent external body has formally issued a certification. Do not use this term based on internal tests alone.

Passing selected minimum test signals must not be presented as proof of complete accuracy in all operating conditions.

## 7. Research/reporting value

For academic work on Tunisian song and production change, the feature should support longitudinal and corpus-based description. It should help explain how works differ, not reduce musical diversity to a single score. Technical measurements, musical analysis, and researcher interpretation must remain visibly distinct.

## 8. Acceptance criteria for future implementation

- User can select multiple works and optionally select one comparison anchor.
- The interface displays each work's own values and identity descriptors.
- Differences are calculated with correct units and transparent formulas.
- No aggregate artistic score, ranking, or winner is generated.
- EBU-related values include the relevant measurement/validation status.
- Missing or unvalidated data is clearly marked.
- Visualizations do not imply a universal ideal or target.
- Reports include a note: “EBU is a technical reference, not an aesthetic standard.”
- Automated tests cover difference calculations, missing values, units, and the absence of ranking/quality-score fields.
- Documentation and UI distinguish measurement from interpretation.

## 9. Scope boundary

This document records the agreed product and methodological direction. It does not claim that the comparison interface has been implemented, nor that TNMAA has obtained EBU certification or complete EBU conformity. Implementation should follow only after the current analysis pipeline and validation status are reviewed.
