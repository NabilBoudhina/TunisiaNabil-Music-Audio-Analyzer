# Academic Benchmark Report Protocol — TNMAA V0.9.8

## Purpose
Generate a portable academic PDF from the benchmark dashboard without changing the underlying measurements.

## Endpoint
`GET /api/benchmarks/{set_id}/report.pdf?lang=ar|fr|en`

## Report contents
1. Benchmark identity and report-generation timestamp.
2. Coverage counts for linked and unlinked tracks.
3. Track inventory with year, title, role, linked analysis ID, source filename, and measurement status.
4. Descriptive reference statistics: N, arithmetic mean, sample standard deviation where N >= 2, minimum, and maximum.
5. Experimental-track raw values, reference means, differences, and Z-scores where mathematically defined.
6. Optional chart of available experimental Z-scores.
7. Methodological notes and interpretation warning.

## Data integrity
The PDF is generated from the same `_benchmark_report` payload as the JSON and CSV endpoints. It does not independently analyze audio, infer missing values, impute absent measurements, or change the linked benchmark records. The report timestamp is metadata only.

## Interpretation
Statistics describe the currently linked reference subset. Small or compositionally narrow samples limit generalization. A Z-score is a standardized descriptive deviation, not a quality score and not evidence of influence, copying, causation, or stylistic similarity. LRA and tempo remain approximate/estimated indicators requiring independent listening verification.

## Languages
Arabic is the endpoint default. French and English are available through the `lang` query parameter. Arabic shaping depends on the optional shaping libraries already used by the existing report module.
