# Research Readiness & Data Audit Protocol — V1.0.0

## Purpose
The audit summarizes whether a benchmark corpus has the minimum data coverage and documentation expected for a subsequent human-led research review. It is a completeness aid, not a quality score or scientific certification.

## Checks
1. Benchmark track records exist.
2. Reference analyses are linked.
3. Experimental analysis is linked separately.
4. At least one core acoustic measurement type is available.
5. At least three distinct reference years contain linked analyses before a descriptive temporal trend is considered estimable.
6. Recording provenance metadata exists.
7. Rights status has been documented for at least one recording.

## Metadata interpretation
Recording-level metadata are counted separately from benchmark-track links. In the current schema, the readiness report does not assume a metadata row belongs to a particular benchmark track. Rights values are researcher-entered documentation and are not legal determinations.

## Statuses
- `incomplete`: no benchmark track records were found (blocking condition).
- `needs_documentation`: one or more non-blocking coverage/documentation checks are not met.
- `checks_passed`: all configured completeness checks passed. This does not mean the dataset is representative, the analysis is valid, or the rights position has been legally verified.

## Interpretation and limitations
- Missing measurements are not imputed.
- A linked analysis does not establish that the audio file is the correct recording/version of the named song.
- Three reference years is a minimum computational threshold for a descriptive OLS trend, not a guarantee of statistical power.
- The audit does not test sampling bias, annotation reliability, model validity, mix comparability, loudness normalization, or cultural interpretation.
- Human review and documented source/version decisions remain necessary.
